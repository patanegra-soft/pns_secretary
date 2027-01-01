# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""The JSON the Tools export writes, and the one Import reads back.

Export writes the rows. Import puts them back. A process does not keep a
list of verbs, roles or jobs and throw the rest away: that is how a
backup loses company data for no reason.

A key this instance has never heard of is not an error: it is left out,
``unheard`` says so, and the rest of the file still goes in. A line without a field name
is not a line — the column cannot exist. Recovering what can be recovered
beats stopping at the first hole.
"""


def kinds_from_payload(payload):
    """Kind rows from whatever shape the file came in."""
    if isinstance(payload, dict):
        rows = payload.get('kinds')
        if isinstance(rows, list):
            return [kind_values(row) for row in rows if kind_values(row)]
    return []


def scripts_from_payload(payload):
    """Script rows from a wrapped file, a list, or a single script."""
    rows = []
    if isinstance(payload, list):
        rows = payload
    elif isinstance(payload, dict):
        wrapped = payload.get('scripts')
        if isinstance(wrapped, list):
            rows = wrapped
        elif payload.get('key'):
            rows = [payload]
    return [row for row in rows if isinstance(row, dict) and row.get('key')]


def unheard(payload):
    """What the file brings and the import does not take.

    ``(fields, rows)``: ``{(section, field): times}`` and ``{section: times}``,
    the second for what is not a row that can exist. What is known is what the
    readers below give back, so there is no list of fields to keep. A version
    an old file carries is nobody's data: it is ignored.
    """
    fields, rows = {}, {}

    def look(section, row, read):
        for name in row:
            if name not in read and 'version' not in str(name):
                fields[section, str(name)] = fields.get((section, str(name)), 0) + 1

    def each(section, found, reader, beside):
        if found is None:
            return
        for row in found if isinstance(found, list) else [found]:
            read = reader(row)
            if read is None:
                rows[section] = rows.get(section, 0) + 1
                continue
            look(section, row, set(read) | beside)
            if section == 'scripts':
                each('lines', row.get('lines'), line_values, {'langs'})

    def script(row):
        # One with a key and no job is said by its key when it is put in.
        if isinstance(row, dict) and row.get('key'):
            return script_head(dict(row, job=row.get('job') or '?'))
        return None

    if isinstance(payload, dict) and not isinstance(payload.get('scripts'), list) and payload.get('key'):
        # One script alone: the document is the row.
        each('scripts', [payload], script, {'langs', 'lines', 'what', 'kinds'})
        each('kinds', payload.get('kinds'), kind_values, {'langs'})
    elif isinstance(payload, dict):
        look('file', payload, {'what', 'kinds', 'scripts'})
        each('kinds', payload.get('kinds'), kind_values, {'langs'})
        each('scripts', payload.get('scripts'), script, {'langs', 'lines'})
    else:
        each('scripts', payload, script, {'langs', 'lines'})
    return fields, rows


def kind_values(row):
    """Kind fields. None when it cannot be stored (no key, no table)."""
    if not isinstance(row, dict):
        return None
    key = str(row.get('key') or '').strip()
    model = str(row.get('model_name') or '').strip()
    if not key or not model:
        return None
    name = row.get('name') or key
    if not isinstance(name, str):
        name = str(name)
    return {
        'key': key,
        'name': name.strip() or key,
        'model_name': model,
        'values_json': row.get('values_json') or False,
        'open_json': row.get('open_json') or False,
        'sequence': _int(row.get('sequence'), 10),
        'active': _bool(row.get('active'), True),
    }


def script_head(row):
    """Template fields without lines. None when the row cannot be a script."""
    if not isinstance(row, dict):
        return None
    key = str(row.get('key') or '').strip()
    job = str(row.get('job') or '').strip()
    if not key or not job:
        return None
    return {
        'key': key,
        'kind_key': str(row.get('kind_key') or '').strip(),
        'model_name': str(row.get('model_name') or '').strip(),
        'job': job,
        'heading': row.get('heading') or False,
        'done_line': row.get('done_line') or False,
        'button': row.get('button') or False,
        'who_field': row.get('who_field') or False,
        'who_label': row.get('who_label') or False,
        'who_aka': row.get('who_aka') or False,
        'when_field': row.get('when_field') or False,
        'from_label': row.get('from_label') or False,
        'to_label': row.get('to_label') or False,
        'from_aka': row.get('from_aka') or False,
        'to_aka': row.get('to_aka') or False,
        'everyone_aka': row.get('everyone_aka') or False,
        'sequence': _int(row.get('sequence'), 10),
        'active': _bool(row.get('active'), True),
        'seeded': _bool(row.get('seeded'), False),
        'seed_print': row.get('seed_print') or False,
    }


def line_values(line):
    """Known line fields, or None when it cannot be a column."""
    if not isinstance(line, dict):
        return None
    field = str(line.get('field_name') or '').strip()
    if not field:
        return None
    role = line.get('role') or 'ask'
    if not isinstance(role, str):
        role = str(role)
    return {
        'sequence': _int(line.get('sequence'), 10),
        'field_name': field,
        'label': line.get('label') or False,
        'aka': line.get('aka') or False,
        'default_value': line.get('default_value') or False,
        'required': _bool(line.get('required'), False),
        'role': role,
        'domain': line.get('domain') or False,
        'reads': line.get('reads') or False,
        'is_link': _bool(line.get('is_link'), False),
        'provider': line.get('provider') or False,
        'propose_from': line.get('propose_from') or False,
        'guide_context': line.get('guide_context') or False,
    }


def spoken_map(row):
    """``{lang: {field: text}}`` from a file. An old file has none.

    The English source stays in the field itself. This is every other
    language the export found on the row. A language this instance does
    not have is the caller's problem; here the map is only read.
    """
    raw = row.get('langs') if isinstance(row, dict) else None
    if not isinstance(raw, dict):
        return {}
    out = {}
    for code, values in raw.items():
        if not isinstance(code, str) or not code.strip():
            continue
        if not isinstance(values, dict):
            continue
        kept = {}
        for name, text in values.items():
            if isinstance(name, str) and isinstance(text, str) and text.strip():
                kept[name] = text
        if kept:
            out[code.strip()] = kept
    return out


def lines_of(row):
    """Usable lines of one script, in the order the file lists them.

    Broken ones are dropped. The number on each line is that position:
    a file that repeated a number used to leave the tie to whichever row
    was created first.
    """
    if not isinstance(row, dict):
        return []
    out = []
    for line in row.get('lines') or []:
        values = line_values(line)
        if not values:
            continue
        spoken = spoken_map(line)
        if spoken:
            values['langs'] = spoken
        out.append(values)
    return in_natural_order(out)


def in_natural_order(lines):
    """The list is the order. The number is the place in that list.

    When two lines share a number, the one earlier in the file stays
    earlier. The numbers written back are 1, 2, 3 so the next read has
    no tie to break.
    """
    paired = []
    for index, values in enumerate(lines or []):
        number = values.get('sequence')
        if not isinstance(number, int):
            number = index
        paired.append((number, index, values))
    paired.sort(key=lambda item: (item[0], item[1]))
    out = []
    for place, (_number, _index, values) in enumerate(paired, start=1):
        one = dict(values)
        one['sequence'] = place
        out.append(one)
    return out


def backup_langs(record):
    """Words that are not the English source, by installed language.

    Read off the row, not out of a catalog: a person may have changed
    «Cliente» and a backup has to keep that change. English is already
    the field value, so it is not copied again.
    """
    names = [
        name for name, field in record._fields.items()
        if getattr(field, 'translate', False) and getattr(field, 'store', False)
        and not getattr(field, 'compute', None)
    ]
    if not names:
        return {}
    source = record.with_context(lang=False)
    out = {}
    Lang = record.env['res.lang'].sudo()
    for lang in Lang.search([('active', '=', True)]):
        code = lang.code or ''
        if not code or code == 'en_US' or code.startswith('en_'):
            continue
        spoken = record.with_context(lang=code)
        bucket = {}
        for name in names:
            said = spoken[name] or ''
            base = source[name] or ''
            if isinstance(said, str) and said and said != base:
                bucket[name] = said
        if bucket:
            out[code] = bucket
    return out


def compact(value):
    """Drop blank text. False is a value: inactive, not required, not a link."""
    if isinstance(value, dict):
        out = {}
        for key, item in value.items():
            cleaned = compact(item)
            if cleaned is None or cleaned == '':
                continue
            out[key] = cleaned
        return out
    if isinstance(value, list):
        return [
            compact(item) if isinstance(item, dict) else item
            for item in value
        ]
    return value


def _int(value, default):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _bool(value, default):
    if value is None:
        return default
    return bool(value)
