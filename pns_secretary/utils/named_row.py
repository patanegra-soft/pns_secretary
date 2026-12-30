# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""Which row a few spoken words mean, and enough on it to tell it apart.

«Acme, the one in Exampleton» is a name and a town. Looked up by name it is
three customers, looked up by town it is forty: only both at once make it
one. So every word is looked for in everything the row carries, and the
rows that hold the most of them come first. No list of words to skip is
kept here: a word half the table holds says nothing, in any language.

What nobody can settle is left to a tap, and the order of that list is what
this person uses most.
"""
from __future__ import annotations

import re
import unicodedata

_WORD = re.compile(r'\w+', re.UNICODE)
_TOKEN = re.compile(r'^\{([a-z0-9_]+)\}$', re.IGNORECASE)
#: A word this many rows hold tells none of them apart.
_TOO_COMMON = 300
#: Records looked back on to know what somebody uses.
_LOOK_BACK = 2000
#: From this length a word is taken as saying something by itself.
_STRONG = 4
#: Where a row is, on any model that keeps an address.
_PLACE = ('street', 'city')


# ── A list that hangs from another field ─────────────────────────────────

def hangs_on(domain):
    """Fields named in braces in a domain: «{partner_id}».

    The addresses on offer are those of the customer already on the card,
    and the line says so in its own domain.
    """
    out = []
    for leaf in domain or []:
        if not isinstance(leaf, (list, tuple)) or len(leaf) != 3:
            continue
        match = _TOKEN.match(leaf[2]) if isinstance(leaf[2], str) else None
        if match and match.group(1) not in out:
            out.append(match.group(1))
    return out


def filled_domain(domain, values):
    """The domain with what is on the card, or ``None`` while it is not."""
    out = []
    for leaf in domain or []:
        if isinstance(leaf, (list, tuple)) and len(leaf) == 3 \
                and isinstance(leaf[2], str):
            match = _TOKEN.match(leaf[2])
            if match:
                value = (values or {}).get(match.group(1))
                if not value:
                    return None
                leaf = [leaf[0], leaf[1], value]
        out.append(leaf)
    return out


# ── The words ────────────────────────────────────────────────────────────

def _fold(text):
    norm = unicodedata.normalize('NFKD', text)
    return ''.join(ch for ch in norm if not unicodedata.combining(ch))


def words_of(said):
    """The words worth looking for, once each."""
    out, seen = [], set()
    for word in _WORD.findall(said or ''):
        key = _fold(word).casefold()
        if key in seen or (len(key) < 3 and not key.isdigit()):
            continue
        seen.add(key)
        out.append(word)
    return out


def _is_strong(word):
    return len(word) >= _STRONG or word.isdigit()


def _columns(Model, fields, below):
    """The columns to look in, and the same ones on the rows below it."""
    out = list(fields)
    kids = Model._fields.get('child_ids') if below else None
    if kids is not None and getattr(kids, 'comodel_name', '') == Model._name:
        out += ['child_ids.%s' % name for name in fields]
    return out


def _holding(Model, word, columns, domain):
    """Rows that carry this word anywhere. None when it says nothing."""
    leaves = []
    for spelt in sorted({word, _fold(word)}):
        leaves += [(name, 'ilike', spelt) for name in columns]
    if not leaves:
        return set()
    found = Model.search(
        list(domain or []) + ['|'] * (len(leaves) - 1) + leaves,
        limit=_TOO_COMMON + 1,
    )
    ids = set(found.ids)
    return set() if len(ids) > _TOO_COMMON else ids


def coverage(Model, said, fields, domain=None, below=True):
    """``{id: (words it holds, those that say something by themselves)}``.

    And how many of each the best row could have held.
    """
    held, useful, strong = {}, 0, 0
    columns = _columns(Model, fields, below)
    for word in words_of(said):
        ids = _holding(Model, word, columns, domain)
        if not ids:
            continue
        useful += 1
        strong += 1 if _is_strong(word) else 0
        for row_id in ids:
            both = held.get(row_id, (0, 0))
            held[row_id] = (
                both[0] + 1, both[1] + (1 if _is_strong(word) else 0),
            )
    return held, useful, strong


def the_one(held, useful, enough=2):
    """The only row the words can mean, or ``None`` while there is a doubt.

    One word is not an answer: it takes ``enough`` of them on the same row
    and on no other.
    """
    if not held:
        return None
    best = max(strong for _all, strong in held.values())
    if best >= enough:
        top = [i for i, (_all, strong) in held.items() if strong == best]
        if len(top) == 1:
            return top[0]
        most = max(held[i][0] for i in top)
        if most == useful and useful > best:
            top = [i for i in top if held[i][0] == most]
            if len(top) == 1:
                return top[0]
    return None


# ── What tells two rows apart ────────────────────────────────────────────

def used_counts(env, model, field, ids):
    """``{id: (times by this person, times by anybody)}`` on that model.

    Read off the records themselves, with the rights of whoever asks.
    """
    out = {}
    if not model or not ids:
        return out
    try:
        Model = env[model].with_context(active_test=False)
        if field not in Model._fields:
            return out
        rows = Model.search(
            [(field, 'in', list(ids))], order='id desc', limit=_LOOK_BACK,
        ).read([field, 'create_uid'], load='')
    except Exception:
        return out
    for row in rows:
        row_id = _plain(row.get(field))
        mine, every = out.get(row_id, (0, 0))
        out[row_id] = (
            mine + (1 if _plain(row.get('create_uid')) == env.uid else 0),
            every + 1,
        )
    return out


def _plain(value):
    return value[0] if isinstance(value, (list, tuple)) and value else value


def place_of(row):
    """Street and town, when the row keeps them."""
    said = []
    for name in _PLACE:
        try:
            value = row[name] if name in row._fields else ''
        except Exception:
            value = ''
        if value and str(value).strip():
            said.append(' '.join(str(value).split()))
    return ', '.join(said)


def dressed(env, relation, rows, model='', field='', label=''):
    """The rows as a list to tap: most used first, with where each one is.

    ``rows`` keep their order between two that are used the same.
    """
    rows = [dict(row) for row in rows or []]
    if not rows:
        return rows
    ids = [row['id'] for row in rows]
    used = used_counts(env, model, field, ids)
    try:
        found = {rec.id: rec for rec in env[relation].browse(ids)}
    except Exception:
        found = {}
    rows.sort(key=lambda row: (
        -row.pop('rank', 0),
        -used.get(row['id'], (0, 0))[0],
        -used.get(row['id'], (0, 0))[1],
    ))
    for row in rows:
        bits = []
        rec = found.get(row['id'])
        place = place_of(rec) if rec is not None else ''
        if place:
            bits.append(place)
        times = used.get(row['id'], (0, 0))[1]
        if times and label:
            bits.append('%s: %s' % (label, times))
        if bits:
            row['detail'] = ' · '.join(bits)
    return rows
