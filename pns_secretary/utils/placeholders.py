# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""Words in braces that stand for something the server knows.

A card that opens with the salesperson already on it is a field nobody has
to say out loud. Writing a user id into a script would tie it to one
instance and to one person; «{user}» is whoever is dictating.

The same braces name a field of the record on the line that closes a
script: «Notice {sequence_code} created». One syntax, because somebody who
learned it on the defaults should not have to learn another one below.

One tuple holds what exists. The legend on screen is built from it, so the
day a word is added the screen says so without anybody remembering to.
"""
from __future__ import annotations

import re

_BRACES = re.compile(r'\{([a-z0-9_]+)\}', re.IGNORECASE)

#: Token, and what it stands for. The English here is what the catalogs
#: translate; the token in braces is never translated.
KNOWN = (
    ('user', 'whoever is dictating'),
    ('today', "today's date"),
    ('company', 'the company they are in'),
)


def tokens():
    return tuple(name for name, _what in KNOWN)


def named_in(text):
    """Column names written in braces in a sentence."""
    return tuple(_BRACES.findall(text or ''))


def kept_as_is(text):
    """Record columns named in a closing line, not the session words.

    ``{user}`` is whoever is dictating. ``{sequence_code}`` is the
    record's own reference: used to find it, never written back.
    """
    known = set(tokens())
    return tuple(
        name for name in named_in(text)
        if name.lower() not in known
    )


def legend(say=None):
    """The session words in braces, one code per line.

    ``say`` translates the explanation; without it the English stands.
    A column named on a closing line is added by the form from that
    sentence, not from this list: putting it here would fill it as a
    company.
    """
    said = say or (lambda text: text)
    return '\n'.join(
        '{%s}  %s' % (name, said(what)) for name, what in KNOWN
    )


def holds_token(text):
    """Whether this is a word in braces rather than something typed out."""
    return bool(_BRACES.search(text or ''))


def stands_for(env, name):
    """What one word stands for right now, as ``(value, said)`` or ``None``.

    Asked one at a time and only for the words a sentence actually has:
    reading the user and the company to fill in a line that mentions
    neither is three queries for nothing.
    """
    token = (name or '').lower()
    if token not in tokens():
        return None
    try:
        if token == 'today':
            day = _today(env)
            return (day, day)
        user = env.user
        if token == 'user':
            return (user.id, user.display_name or user.name or '')
        company = user.company_id
        return (company.id, company.display_name or company.name or '')
    except Exception:
        return None


def _today(env):
    from odoo import fields as odoo_fields

    return odoo_fields.Date.context_today(env['res.users'])


def resolve_field(env, text, field):
    """What this default means for one field, as ``(value, said)``.

    A relation wants an id and the words to show beside it; everything else
    wants the words. ``None`` when the token stands for nothing this field
    can hold, so the line is simply left blank rather than half filled.
    """
    raw = (text or '').strip()
    if not raw:
        return None
    match = _BRACES.fullmatch(raw)
    if match is None:
        # Typed out, not a token. A date or a word goes in as it stands.
        return (raw, raw)
    got = stands_for(env, match.group(1))
    if got is None:
        return None
    value, said = got
    if (field or {}).get('type') == 'many2one':
        return (value, said) if isinstance(value, int) else None
    if isinstance(value, int):
        # A number where words are wanted says nothing to anybody.
        return (said, said)
    return (value, said)


def fill(env, text, record=None):
    """Every word in braces in a sentence, replaced by what it stands for.

    A word that stands for nothing here is left alone rather than blanked:
    a sentence with a hole in it reads as a bug, and the braces at least
    say which field went missing.
    """
    said = (text or '')
    if not said:
        return ''

    def swap(match):
        name = match.group(1)
        known = stands_for(env, name)
        if known is not None:
            return str(known[1])
        if record is not None:
            got = _off_record(record, name)
            if got:
                return got
        return match.group(0)

    return _BRACES.sub(swap, said)


def _off_record(record, name):
    """One field of the record as a person would read it."""
    try:
        if name not in record._fields:
            return ''
        value = record[name]
    except Exception:
        return ''
    if not value:
        return ''
    read = getattr(value, 'display_name', None)
    text = (read or str(value)).strip()
    # Odoo sequences sit on ``/`` until numbering runs. That slash is
    # not a reference anybody says out loud.
    if not text or text == '/':
        return ''
    return text
