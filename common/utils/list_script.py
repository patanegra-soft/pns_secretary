# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""A list asked out loud: the template's filters, and the two days.

Nothing here is a record being written. The filter is a row the shell
can watch, the same as an add: the phone places a sentence onto it and,
once it is accepted, the server reads the rows.
"""
from __future__ import annotations

import re
from datetime import date, datetime, timedelta
from html import escape

#: The two days are not columns of the record. They bound one column the
#: kind names.
FROM = '__from__'
TO = '__to__'
EVERYONE = '__everyone__'
#: Not a filter. Marks this listing as “pick one, then Accept” (edit)
#: rather than “show every row” (list). Kept on the row so a pocket
#: restore still knows which of the two it is.
PICKING = '__picking__'

_ISO = re.compile(r'^\d{4}-\d{2}-\d{2}$')


def as_iso_day(said, formats=()):
    """A calendar day, or nothing. ISO first; then the phone's own format.

    The value on the filter is ISO. The card paints it in the user's
    date format, and a model that copies what it sees on screen answers
    that way. A phrase that is not a day is left out, not guessed.
    """
    text = (said or '').strip()
    if not text:
        return ''
    if _ISO.match(text):
        return text[:10]
    for fmt in formats or ():
        if not fmt:
            continue
        try:
            return datetime.strptime(text, fmt).date().isoformat()
        except (TypeError, ValueError):
            continue
    return ''


def is_picking(values):
    """Edit-find, not a table of every match."""
    return bool((values or {}).get(PICKING))


def picked_rows(rows):
    """One line each, labelled as the first table cell (the code)."""
    out = []
    for row in rows or []:
        rid = row.get('id')
        if not rid:
            continue
        cells = list(row.get('cells') or [])
        name = (cells[0] if cells else '') or str(rid)
        out.append({'id': rid, 'name': name})
    return out


def defaults(user_id, user_name, today, who=None):
    """The filter as it opens: the last thirty days, and a who if there is one."""
    day = today if isinstance(today, date) else date.fromisoformat(str(today)[:10])
    start = day - timedelta(days=30)
    values = {
        FROM: start.isoformat(),
        TO: day.isoformat(),
    }
    labels = {
        FROM: start.isoformat(),
        TO: day.isoformat(),
    }
    if who:
        values[who] = [user_id] if user_id else []
        values[EVERYONE] = False
        labels[who] = user_name or ''
    return values, labels


def _filters_of(spec):
    return [
        filt for filt in (spec.get('filters') or [])
        if isinstance(filt, dict) and filt.get('field')
    ]


def _filter_of(spec, name):
    for filt in list(_filters_of(spec)) + list(spec.get('heard') or []):
        if filt.get('field') == name:
            return filt
    return None


#: What a list can hear from the edit script, besides the lines it shows.
#: Free text is not a filter: a sentence falls into the notes and the
#: search stops meaning anything. A short word still uses ``ilike``.
HEARABLE = frozenset((
    'char', 'selection', 'many2one', 'many2many',
    'integer', 'float', 'monetary', 'date', 'datetime',
))


def hearable(ftype):
    return (ftype or '') in HEARABLE


def _heard_item(filt):
    name = filt.get('field')
    item = {
        'name': name,
        'label': filt.get('label') or name,
        'type': filt.get('type') or 'char',
        'relation': filt.get('relation') or '',
        'also': list(filt.get('also') or []),
        'source': 'edit',
    }
    if item['type'] in ('many2one', 'many2many'):
        item['many'] = bool(filt.get('many')) or item['type'] == 'many2many'
    pairs = filt.get('selection') or []
    if item['type'] == 'selection' and pairs:
        item['options'] = [label for _value, label in pairs if label]
    return item


def heard_fields(spec, relation='', who_also=None):
    """What a sentence may name: the card, plus the edit script.

    The card is what is asked up front. The rest is heard and, once said,
    shown. A field the sentence never touches stays off the card.
    """
    out = asked_fields(spec, relation, who_also)
    seen = {field['name'] for field in out}
    for filt in spec.get('heard') or []:
        name = filt.get('field')
        if not name or name in seen or not hearable(filt.get('type')):
            continue
        out.append(_heard_item(filt))
        seen.add(name)
    return out


def with_pick_lists(env, model, fields):
    """The loupe's rows, the same list an edit card opens.

    Only a line marked pick list. A long table stays a search: options_of
    hands back nothing past the cap, and the phone then draws no loupe.
    """
    from odoo.addons.pns_secretary.utils.draft_script import options_of

    out = []
    for field in fields or []:
        if not field.get('listable'):
            out.append(field)
            continue
        rows = options_of(env, model, field, {
            'domain': field.get('domain') or [],
            'reads': field.get('reads') or '',
        })
        one = dict(field)
        one['choices'] = rows
        out.append(one)
    return out


def shown_fields(spec, values, labels, relation='', who_also=None):
    """The card: every select line, and an edit field only after it was said."""
    out = asked_fields(spec, relation, who_also)
    seen = {field['name'] for field in out}
    vals = values or {}
    labs = labels or {}
    for filt in spec.get('heard') or []:
        name = filt.get('field')
        if not name or name in seen or not hearable(filt.get('type')):
            continue
        raw = vals.get(name)
        said = labs.get(name)
        said = said.strip() if isinstance(said, str) else ''
        if raw in (None, '', False, [], ()) and not said:
            continue
        out.append(_heard_item(filt))
        seen.add(name)
    return out


def _match_selection(filt, said):
    wanted = (said or '').strip().casefold()
    if not wanted:
        return None, None
    for value, label in filt.get('selection') or []:
        if (label or '').strip().casefold() == wanted:
            return value, label or str(value)
        if str(value).casefold() == wanted:
            return value, label or str(value)
    return None, None


def asked_fields(spec, relation='', who_also=None):
    """What the card asks, in the shape a sentence is split on."""
    out = []
    seen = set()
    for filt in _filters_of(spec):
        name = filt['field']
        if name in seen:
            continue
        seen.add(name)
        ftype = filt.get('type') or 'char'
        item = {
            'name': name,
            'label': filt.get('label') or name,
            'type': ftype,
            'relation': filt.get('relation') or '',
            'also': list(filt.get('also') or []),
            'source': 'form',
            'domain': list(filt.get('domain') or []),
            'reads': filt.get('reads') or '',
            'listable': bool(filt.get('listable')),
        }
        if ftype == 'many2one':
            item['many'] = bool(filt.get('many'))
        out.append(item)
    who = spec.get('who') or ''
    if who and who not in seen:
        out.insert(0, {
            'name': who,
            'label': spec.get('who_label') or who,
            'type': 'many2one',
            'relation': relation or '',
            'many': True,
            'everyone': list(spec.get('everyone') or []),
            'also': list(who_also or []),
            'source': 'form',
        })
    out.extend([
        {
            'name': FROM,
            'label': spec.get('from_label') or 'From',
            'type': 'date',
            'relation': '',
            'also': list(spec.get('from_also') or []),
            'source': 'form',
        },
        {
            'name': TO,
            'label': spec.get('to_label') or 'To',
            'type': 'date',
            'relation': '',
            'also': list(spec.get('to_also') or []),
            'source': 'form',
        },
    ])
    return out


def _pieces(said):
    return [part.strip() for part in (said or '').split('|') if part.strip()]


def _is_everyone(spec, said):
    words = {
        word.strip().casefold()
        for word in (spec.get('everyone') or []) if str(word).strip()
    }
    return (said or '').strip().casefold() in words


def _lookup_rows(lookup, said, field_name):
    """Rows, and whether the search stopped before the end.

    A lookup may still return a bare list. Then nothing was cut.
    """
    try:
        got = lookup(said, field_name)
    except TypeError:
        got = lookup(said)
    if isinstance(got, tuple) and len(got) == 2:
        return list(got[0] or []), bool(got[1])
    return list(got or []), False


def _place_many2one(spec, values, labels, choices, heard, name, said, lookup,
                    everyone=False, many=True, label=''):
    pieces = _pieces(said)
    if everyone and len(pieces) == 1 and _is_everyone(spec, pieces[0]):
        values[name] = []
        values[EVERYONE] = True
        labels[name] = pieces[0]
        heard.append(name)
        return
    ids, names, pending = [], [], []
    for part in pieces:
        if everyone and _is_everyone(spec, part):
            continue
        rows, more = _lookup_rows(lookup, part, name)
        if len(rows) == 1 and not more:
            ids.append(rows[0]['id'])
            names.append(rows[0]['name'])
        elif len(rows) > 1 or more:
            pending.append(part)
            choices.append({
                'field': name,
                'label': label or name,
                'said': part,
                'rows': rows,
                'more': more,
            })
    if not ids and not pending:
        return
    if not many:
        ids, names = ids[:1], names[:1]
    values[name] = ids
    if everyone:
        values[EVERYONE] = False
    labels[name] = ', '.join(names)
    heard.append(name)


def _shout(env, text):
    try:
        from odoo.addons.pns_secretary.utils.open_text import shout
        return shout(env, text)
    except ImportError:
        return text


def _paint_when(env, raw, kind='date'):
    try:
        from odoo.addons.pns_secretary.utils.open_text import paint_when
        return paint_when(env, raw, kind)
    except ImportError:
        return '' if raw is None else str(raw).strip()


def place(spec, values, labels, spoken, lookup, env=None):
    """Fold what was just said into the filter.

    ``lookup(said, field)`` is ``[{id, name}, ...]``. A leftover who
    replaces the previous one. A piece that names several people comes
    back as a choice and does not wipe the ones in the same sentence
    that named exactly one.
    """
    who = spec.get('who') or ''
    values = dict(values or {})
    labels = dict(labels or {})
    choices = []
    heard = []
    for name, said in (spoken or {}).items():
        if name == who:
            _place_many2one(
                spec, values, labels, choices, heard, name, said, lookup,
                everyone=True, many=True,
                label=spec.get('who_label') or who,
            )
            continue
        filt = _filter_of(spec, name)
        if filt and filt.get('type') in ('many2one', 'many2many'):
            _place_many2one(
                spec, values, labels, choices, heard, name, said, lookup,
                everyone=False,
                many=bool(filt.get('many')) or filt.get('type') == 'many2many',
                label=filt.get('label') or name,
            )
            continue
        if filt and filt.get('type') == 'selection':
            stored, label = _match_selection(filt, said)
            if stored is None:
                continue
            values[name] = stored
            labels[name] = label
            heard.append(name)
            continue
        if filt and filt.get('type') == 'integer':
            try:
                values[name] = int(str(said).strip())
            except (TypeError, ValueError):
                continue
            labels[name] = str(values[name])
            heard.append(name)
            continue
        if filt and filt.get('type') in ('float', 'monetary'):
            try:
                values[name] = float(str(said).strip().replace(',', '.'))
            except (TypeError, ValueError):
                continue
            labels[name] = str(values[name])
            heard.append(name)
            continue
        if filt and filt.get('type') in ('date', 'datetime'):
            day = as_iso_day(said)
            if not day:
                continue
            values[name] = day
            labels[name] = _paint_when(env, day, filt.get('type'))
            heard.append(name)
            continue
        if filt:
            text = (said or '').strip()
            if (filt.get('type') or 'char') in ('char', 'text', 'html'):
                text = _shout(env, text)
            values[name] = text
            labels[name] = text
            heard.append(name)
            continue
        if name in (FROM, TO):
            day = as_iso_day(said)
            if not day:
                continue
            values[name] = day
            labels[name] = _paint_when(env, day, 'date')
            heard.append(name)
    return values, labels, choices, heard


def choose(spec, values, labels, picked):
    """One row tapped off a choice, added to that field."""
    who = spec.get('who') or ''
    field = picked.get('field') or who
    values = dict(values or {})
    labels = dict(labels or {})
    pid = picked.get('id')
    if not pid or not field:
        return values, labels
    filt = _filter_of(spec, field)
    many = True if field == who and filt is None else bool(
        (filt or {}).get('many') if filt is not None else True,
    )
    if many:
        ids = list(values.get(field) or [])
        if pid not in ids:
            ids.append(pid)
    else:
        ids = [pid]
    values[field] = ids
    if field == who:
        values[EVERYONE] = False
    name = (picked.get('name') or '').strip()
    if many:
        prev = (labels.get(field) or '').strip()
        if name and name not in prev.split(', '):
            labels[field] = (prev + ', ' + name).strip(', ') if prev else name
    elif name:
        labels[field] = name
    return values, labels


def is_ready(spec, values, choices=None):
    """The Accept can run: both days, a who if the template still has one.

    Code and area are optional. Defaults already fill the days. Waiting
    on a spoken sentence left a card that had everything it needed silent
    until somebody talked.
    """
    if choices:
        return False
    vals = values or {}
    if not vals.get(FROM) or not vals.get(TO):
        return False
    who = spec.get('who') or ''
    if not who:
        return True
    if vals.get(EVERYONE):
        return True
    return bool(vals.get(who))


def day_after(iso):
    """The morning after this calendar day, as ISO. Exclusive upper bound."""
    day = date.fromisoformat(str(iso)[:10]) + timedelta(days=1)
    return day.isoformat()


def domain_of(spec, fixed, values, when_type='date'):
    """This kind, the day column between the two dates, and the filters.

    Everyone is the absence of a who, not a list of every salesperson.
    A datetime column compared with ``<=`` a calendar day would drop
    everything after midnight on the last day, so that bound is the
    next morning, exclusive.
    """
    who = spec.get('who') or ''
    when = spec.get('when') or ''
    out = [(key, '=', val) for key, val in (fixed or {}).items()]
    vals = values or {}
    if when and vals.get(FROM):
        out.append((when, '>=', vals[FROM]))
    if when and vals.get(TO):
        if when_type == 'datetime':
            out.append((when, '<', day_after(vals[TO])))
        else:
            out.append((when, '<=', vals[TO]))
    if who and not vals.get(EVERYONE):
        ids = list(vals.get(who) or [])
        if ids:
            out.append((who, 'in', ids))
    seen = set()
    for filt in list(_filters_of(spec)) + list(spec.get('heard') or []):
        name = filt.get('field')
        if not name or name in seen or (who and name == who):
            continue
        seen.add(name)
        if not hearable(filt.get('type')):
            continue
        raw = vals.get(name)
        if raw in (None, '', False, [], ()):
            continue
        ftype = filt.get('type') or 'char'
        if ftype in ('char', 'text'):
            out.append((name, 'ilike', raw))
        elif ftype == 'selection':
            out.append((name, '=', raw))
        elif ftype == 'integer':
            out.append((name, '=', int(raw)))
        elif ftype in ('float', 'monetary'):
            out.append((name, '=', float(raw)))
        elif ftype == 'date':
            out.append((name, '=', raw))
        elif ftype == 'datetime':
            out.append((name, '>=', raw))
            out.append((name, '<', day_after(raw)))
        elif ftype in ('many2one', 'many2many'):
            ids = list(raw) if isinstance(raw, (list, tuple)) else [raw]
            ids = [item for item in ids if item]
            if ids:
                out.append((name, 'in', ids))
    return out


def table_html(model, columns, rows):
    """The rows as a table. The code cell opens the record in Odoo.

    ``rows`` is ``[{id, cells}]`` with one cell per column. ``data-id``
    is how the phone puts a pencil on the first cell. Nothing here is a
    mark to talk about.
    """
    if not rows or not columns:
        return ''
    head = ''.join(
        '<th>%s</th>' % escape(col.get('label') or '') for col in columns
    )
    body = []
    for row in rows:
        cells = list(row.get('cells') or [])
        bits = []
        for index, col in enumerate(columns):
            text = cells[index] if index < len(cells) else ''
            shown = escape(text or '')
            if col.get('link') and row.get('id'):
                href = '/web#id=%s&amp;model=%s&amp;view_type=form' % (
                    int(row['id']),
                    escape(model or '', quote=True),
                )
                shown = (
                    '<a class="open-odoo" href="%s" target="_blank" '
                    'rel="noopener">%s</a>'
                    % (href, shown)
                )
            bits.append('<td>%s</td>' % shown)
        try:
            rid = int(row.get('id') or 0)
        except (TypeError, ValueError):
            rid = 0
        mark = ' data-id="%s"' % rid if rid else ''
        body.append('<tr%s>%s</tr>' % (mark, ''.join(bits)))
    return '<table><thead><tr>%s</tr></thead><tbody>%s</tbody></table>' % (
        head, ''.join(body),
    )
