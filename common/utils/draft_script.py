# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""The script of a record being dictated: what it needs and what it has.

Nothing is written while this runs. The draft lives on the phone and comes
back on every call, so a screen that is left half done leaves nothing behind
in Odoo.

Two very different jobs, kept apart on purpose. Which field a spoken phrase
belongs to is language, and is asked. What that phrase points at is a
lookup: the names are in the database, so a wrong one is impossible rather
than unlikely.
"""
from __future__ import annotations

def _cap(env, which):
    """Settings, or the built-in number when this is not a full Odoo env."""
    try:
        from odoo.addons.pns_secretary.utils.row_limits import limit_of
        return limit_of(env, which)
    except Exception:
        return {'choices': 20, 'options': 40, 'list': 100, 'fold': 30}[which]


def _store_open(env, kind, said):
    """Capitals and the language date. A test without the addon keeps the words."""
    try:
        from odoo.addons.pns_secretary.utils.open_text import store_open
        return store_open(env, kind, said)
    except ImportError:
        text = '' if said is None else str(said)
        return text, text


def _paint_when(env, raw, kind='date'):
    try:
        from odoo.addons.pns_secretary.utils.open_text import paint_when
        return paint_when(env, raw, kind)
    except ImportError:
        return '' if raw is None else str(raw)


#: Types that are filled by naming something that already exists.
_RELATIONS = ('many2one',)


def _engine():
    from odoo.addons.pns_ai_mcp.utils import required_fields
    return required_fields


def options_of(env, model, field, spec=None):
    """Everything this field can be, when that is a short enough list.

    A field with a handful of possible values is not a question about
    language at all: the answer is one of these, and saying so is the
    difference between working out that a stuck lift is the lifts business
    area and having to be told which one it is.

    ``spec`` is what the kind says about this field's list: which rows of
    the other model are on it and which column is the one people read. A
    table can hold both the business areas and the sales teams Odoo ships
    with, and eleven rows that all read «Sales» are no list at all.
    """
    if env is None or not model:
        return []
    ftype = field.get('type')
    if ftype == 'selection':
        try:
            got = env[model].fields_get([field['name']])[field['name']]
        except Exception:
            return []
        return [
            {'id': value, 'name': label}
            for value, label in (got.get('selection') or [])
        ]
    if ftype not in _RELATIONS:
        return []
    comodel = field.get('relation')
    if not comodel or comodel not in env:
        return []
    spec = spec or {}
    from odoo.addons.pns_secretary.utils.named_row import hangs_on

    if hangs_on(spec.get('domain')):
        # The list of a customer nobody has named yet.
        return []
    try:
        cap = _cap(env, 'options')
        rows = _listed(
            env[comodel], spec.get('domain') or [],
            (cap + 1) if cap else None,
        )
        if cap is not None and len(rows) > cap:
            return []
        return [
            {'id': row.id, 'name': _reads_as(row, spec.get('reads') or '')}
            for row in rows
        ]
    except Exception:
        return []


def _listed(Model, domain, limit):
    """The rows on the list, falling back to all of them.

    A domain names a column, and a column can be missing on another
    version. Better the whole table than nothing to pick from.
    ``limit`` None is the whole table: this instance asked for no cap.
    """
    if domain:
        try:
            return Model.search(domain, limit=limit)
        except Exception:
            pass
    return Model.search([], limit=limit)


def _reads_as(row, column):
    """What this row says on screen, by the column people actually read."""
    if column:
        try:
            value = row[column]
        except Exception:
            value = None
        if value:
            read = getattr(value, 'display_name', None) or str(value)
            if read:
                return read
    return row.display_name


def script_for(env, kind, record=None, job=None, on_card=None):
    """``{model, label, fields}``: what this kind of record asks for.

    A new one asks for everything it is born needing. One that already
    exists asks only for what its owner says can be changed out loud:
    saying the customer and the day again is dictating the record twice.

    Both come off the template for that job, line by line and in the order
    its lines are in. Worked out on the fly, the create script could not be
    read by anybody until it was already being read out loud.

    Which job this is belongs to the kind, not here: a blank one and an
    existing one are two scripts, and only the kind holds them. Looking
    for which one to change is the select script with nothing filled in:
    the same card the list uses, empty, not a second smaller one.

    ``on_card`` is what the draft already holds: a list that hangs from
    another field is that field's list, and there is none without it.
    """
    from odoo.addons.pns_secretary.utils.named_row import hangs_on

    model = kind.model_name
    one = kind.script() if callable(getattr(kind, 'script', None)) else None
    if one and one.is_unified():
        mode = 'edit' if record is not None else 'create'
        if job in ('edit', 'list-select', 'search') and record is None:
            mode = 'search' if job in ('list-select', 'search') else 'edit'
        asked = _asked_of(env, model, one, mode)
    else:
        asked = _asked_of(
            env, model,
            kind.template_for(job) if job else kind.script_of(record),
        )
    out = []
    for field in asked:
        spec = field.pop('__list__', {})
        rows = options_of(env, model, field, spec)
        hangs = hangs_on(spec.get('domain'))
        # The names go in the sentence that is read; the rows go on the
        # screen. Same list, asked of it in the two ways it gets answered.
        field = dict(
            field,
            options=[row['name'] for row in rows],
            choices=rows,
            read_as=spec.get('reads') or '',
            # Kept even when the list was too long to show: which rows
            # belong on this field is true of the search too, and past
            # forty rows the search is all there is.
            rows_from=[] if hangs else spec.get('domain') or [],
        )
        if hangs:
            field.update(hangs_on=hangs, hangs_domain=spec['domain'])
        out.append(field)
    script = {
        'key': kind.key,
        'label': kind.name,
        'heads': kind.headings(),
        'model': model,
        'fields': out,
    }
    if record is not None:
        script['record'] = {'id': record.id, 'name': _named(record)}
        script['values'], script['labels'] = _as_said(env, record, out)
    elif job in ('edit', 'list-select'):
        # Same card as a change, still looking: a default would look
        # like the record was already picked.
        script['values'], script['labels'] = {}, {}
    else:
        # After the lists: a typed default is a name on that list, not
        # a string waiting to be stored as an id.
        script['values'], script['labels'] = _as_opened(env, out, model)
    for field in out:
        field.pop('starts_as', None)
        if field.get('hangs_on'):
            _hang(env, script, field, on_card or script['values'])
    return script


def _hang(env, script, field, values):
    """This field's list for what is on the card. False while there is none."""
    from odoo.addons.pns_secretary.utils import named_row

    domain = named_row.filled_domain(field['hangs_domain'], values)
    field.update(rows_from=domain or [], choices=[], options=[])
    if domain is None:
        return False
    rows = options_of(env, script.get('model') or '', field, {
        'domain': domain, 'reads': field.get('read_as') or '',
    })
    field['choices'] = named_row.dressed(
        env, field.get('relation'), rows, model=script.get('model') or '',
        field=field['name'], label=script.get('label') or '',
    )
    field['options'] = [row['name'] for row in field['choices']]
    return True


def _belongs(env, field, value):
    """Whether what is on the card is still one of this field's rows."""
    try:
        return bool(env[field['relation']].search_count(
            list(field.get('rows_from') or []) + [('id', '=', value)],
        ))
    except Exception:
        return True


def _keep_hanging(env, script, kept, labels, choices):
    """Bring every hanging field in line with the field it hangs from.

    The address of the customer that was there before goes. The only
    address there is needs nobody to say it. Returns the ones not to ask
    about: on a record that already exists and whose customer did not
    change, an empty address is how it was left, not something owed.
    """
    quiet = set()
    asked = {choice['field'] for choice in choices}
    was = script.get('values') or {}
    for field in script.get('fields') or []:
        above = field.get('hangs_on') or []
        if not above:
            continue
        name = field['name']
        if not _hang(env, script, field, kept):
            kept.pop(name, None)
            labels.pop(name, None)
            continue
        if script.get('record') and all(
                was.get(one) == kept.get(one) for one in above):
            quiet.add(name)
            continue
        if kept.get(name) and not _belongs(env, field, kept[name]):
            kept.pop(name, None)
            labels.pop(name, None)
        if not kept.get(name) and name not in asked \
                and len(field['choices']) == 1:
            kept[name] = field['choices'][0]['id']
            labels[name] = field['choices'][0]['name']
    return quiet


def _as_opened(env, asked, model=None):
    """What a blank card already says, from what each line starts on.

    A default is written on the line, so it is one place and not a rule
    the engine holds. «{user}» is whoever is dictating. Typed-out words
    are a name on that field's list: the source called Customer, the
    priority called Low. Left as they were typed they would go into the
    record as a string where an id belongs.
    """
    from odoo.addons.pns_secretary.utils import placeholders

    values, labels = {}, {}
    for field in asked:
        starts = field.get('starts_as')
        if not starts:
            continue
        if placeholders.holds_token(starts):
            try:
                got = placeholders.resolve_field(env, starts, field)
            except Exception:
                got = None
            if got is None:
                continue
            values[field['name']], labels[field['name']] = got[0], str(got[1])
            continue
        kept, said, _choices = resolve(
            env, {'model': model or '', 'fields': [field]}, {},
            {field['name']: starts},
        )
        if field['name'] not in kept:
            continue
        values[field['name']] = kept[field['name']]
        labels[field['name']] = said.get(field['name'], starts)
    return values, labels


def _named(record):
    try:
        return record.display_name or str(record.id)
    except Exception:
        return str(record.id)


def _asked_of(env, model, template, mode=None):
    """The template's questions, as the fields the rest of this works on.

    A line that names a column this database does not have is skipped
    rather than asked: the template outlived the field, and a question
    nobody can answer would hold the card open forever.
    """
    if not template or not model or model not in env:
        return []
    engine = _engine()
    Model = env[model]
    locked = set()
    try:
        from odoo.addons.pns_secretary.utils import placeholders

        locked = set(placeholders.kept_as_is(
            getattr(template, 'done_line', None) or '',
        ))
    except Exception:
        locked = set()
    out = []
    from odoo.addons.pns_secretary.utils.list_script import EVERYONE, FROM, TO

    lines = template.lines_for(mode) if mode else template.asked_lines()
    for line in lines:
        name = line.field_name
        if name == EVERYONE:
            continue
        if name in (FROM, TO):
            when = (line.reads or '').strip()
            when_type = 'date'
            if when and when in Model._fields:
                when_type = Model._fields[when].type
            out.append({
                'name': name,
                'label': line.label or name,
                'type': 'date',
                'relation': '',
                'source': engine.FROM_FORM,
                'required': False,
                'also': line.words(),
                'starts_as': line.default_value or '',
                'locked': False,
                'when_type': when_type,
                '__list__': {
                    'domain': [],
                    'reads': when,
                },
            })
            continue
        if name not in Model._fields:
            continue
        field = Model._fields[name]
        out.append({
            'name': name,
            'label': line.label or engine._label_of(Model, name),
            'type': field.type,
            'relation': getattr(field, 'comodel_name', None) or '',
            # Owed, or offered and never owed: the line says which, and
            # the card closes on what is owed.
            'source': engine.FROM_MODEL if line.required else engine.FROM_FORM,
            # The card paints the asterisk from this, not from guessing
            # the Odoo form. Add and edit are two scripts: owed on one
            # is offered on the other.
            'required': bool(line.required),
            'also': line.words(),
            'starts_as': line.default_value or '',
            # Named in the closing line: used to find the record, never
            # written. Same structure on every edit script; which column
            # it is belongs to that template's sentence.
            'locked': name in locked,
            'listable': bool(line.listable),
            'propose_from': (
                line.propose_from
                if line.propose_from in Model._fields else ''
            ) or '',
            'guide_context': line.guide_context or '',
            '__list__': {
                'domain': line.rows_domain(),
                'reads': line.reads or '',
            },
        })
    return out


def _as_said(env, record, fields):
    """What the record says today, as values and as words on the card."""
    values, labels = {}, {}
    for field in fields:
        name = field['name']
        try:
            value = record[name]
        except Exception:
            continue
        if value in (None, False, '', []):
            continue
        if field['type'] in _RELATIONS:
            values[name] = value.id
            labels[name] = _reads_as(value, field.get('read_as') or '')
        elif field['type'] == 'selection':
            values[name] = value
            labels[name] = dict(
                env[record._name].fields_get([name])[name].get('selection')
                or [],
            ).get(value, str(value))
        elif field['type'] in ('date', 'datetime'):
            raw = value if isinstance(value, str) else str(value)
            values[name] = raw
            labels[name] = _paint_when(env, raw, field['type'])
        else:
            values[name] = value if isinstance(value, str) else str(value)
            labels[name] = values[name]
    return values, labels


def _field_by_name(fields, name):
    for field in fields:
        if field['name'] == name:
            return field
    return None


def _selection_value(env, script, field, said):
    """What goes in the column, from the option that was read out loud."""
    try:
        got = env[script['model']].fields_get([field['name']])[field['name']]
    except Exception:
        return None
    wanted = (said or '').strip().casefold()
    for value, label in (got.get('selection') or []):
        if (label or '').strip().casefold() == wanted:
            return value
        if str(value).casefold() == wanted:
            return value
    return None


def _text_fields(env, model):
    """Short stored text a record can be recognised by, besides its name.

    Nothing listed by hand: whatever this model happens to keep. Somebody
    who says «the customer in Bailén» is identifying one as surely as by
    name, and searching only names finds nobody and offers nothing.
    """
    out = []
    for name, field in env[model]._fields.items():
        if field.type != 'char' or not getattr(field, 'store', False):
            continue
        if getattr(field, 'related', None) or getattr(field, 'compute', None):
            continue
        if getattr(field, 'groups', None):
            continue  # not everybody may read it, so nobody finds by it
        out.append(name)
    return sorted(out)


def candidates_for(env, field, said, model='', label=''):
    """Rows the spoken words could mean, and whether the list was cut.

    A field with a list of its own never comes back empty-handed. If what
    was said matches none of the business areas, the answer is still one of
    the business areas, and showing them is the whole point of there being
    few enough to show.

    ``model`` is the one being dictated: what this person has used most on
    its records comes first. ``label`` is what that count is called.
    """
    from odoo.addons.pns_secretary.utils import named_row

    catalogue = field.get('choices') or []
    hanging = bool(field.get('hangs_on'))
    if catalogue and not hanging:
        # The list is the whole answer, so it is also the whole search. And
        # a row does not always read as its name: looking «Equipos de
        # Iluminación» up in a table whose name column says «Sales» finds
        # nobody while the row is right there on the list.
        return _from_catalogue(catalogue, said), False
    relation = field.get('relation')
    if not relation or relation not in env:
        return catalogue, False
    from odoo.addons.pns_ai_mcp.utils.name_affinity import search_by_affinity

    # Which rows belong on this field does not stop being true because
    # there are too many of them to show. Left off here, the rule held on
    # the short lists and quietly lapsed on the long ones, which are the
    # ones nobody can check by eye.
    rows_from = field.get('rows_from') or None
    if named_row.hangs_on(rows_from):
        # A filter has no card for the braces to read: every row it is.
        rows_from = None
    cap = _cap(env, 'choices')
    try:
        named = search_by_affinity(
            env, relation, [said], domain=rows_from,
            limit=(cap + 1) if cap else None,
        ) or []
    except Exception:
        return catalogue, False
    # It was given the list and answered from it: that is the one, and
    # asking again which of the near misses it meant is noise.
    wanted = (said or '').strip().casefold()
    exact = [r for r in named if (r.get('name') or '').strip().casefold() == wanted]
    if len(exact) == 1:
        return [{'id': exact[0]['id'], 'name': exact[0]['name']}], False
    # The name is one of the things a row carries. The town, the street and
    # the other name are said in the same breath, and count together.
    held, useful = {}, 0
    try:
        held, useful, _strong = named_row.coverage(
            env[relation], said, _text_fields(env, relation),
            domain=rows_from, below=not hanging,
        )
    except Exception:
        held, useful = {}, 0
    # Few enough to be somebody's own list, one word tells them apart.
    one = named_row.the_one(held, useful, enough=1 if hanging else 2)
    if one:
        return [{'id': one, 'name': _named(env[relation].browse(one))}], False
    names = {row['id']: row['name'] for row in named}
    most = max([count for count, _strong in held.values()] or [0])
    rows = [
        {'id': row_id, 'name': name,
         'rank': 2 * held.get(row_id, (0, 0))[0] + 1}
        for row_id, name in names.items()
    ]
    for row_id, (count, _strong) in held.items():
        # Two words landing together make one word alone a coincidence.
        if row_id in names or (most > 1 and count < 2):
            continue
        rows.append({
            'id': row_id, 'name': _named(env[relation].browse(row_id)),
            'rank': 2 * count,
        })
    if not rows:
        return catalogue, False
    rows = named_row.dressed(
        env, relation, rows, model=model, field=field.get('name') or '',
        label=label,
    )
    more = cap is not None and len(rows) > cap
    return (rows[:cap] if cap else rows), more


def _from_catalogue(rows, said):
    """The rows on the list that the spoken words could mean.

    Said word for word, that one. Said in passing —«iluminación» for the
    lighting business area— the ones it turns up in. Said as nothing on the
    list, all of them, because one of them is still the answer.
    """
    wanted = (said or '').strip().casefold()
    if not wanted:
        return rows
    exact = [row for row in rows if row['name'].strip().casefold() == wanted]
    if len(exact) == 1:
        return exact
    near = [
        row for row in rows
        if wanted in row['name'].casefold() or row['name'].casefold() in wanted
    ]
    return near or rows


def resolve(env, script, values, spoken):
    """Fold what was just said into the draft.

    ``spoken`` is ``{field: what was said for it}``. A value that names one
    record is settled; one that names several comes back as a choice; one
    that names none comes back as still missing.
    """
    fields = script.get('fields') or []
    kept = dict(values or {})
    labels = dict((kept.get('__labels__') or {}))
    kept.pop('__labels__', None)
    choices = []
    model, label = script.get('model') or '', script.get('label') or ''

    def _hangs(name):
        return bool((_field_by_name(fields, name) or {}).get('hangs_on'))

    # What a field hangs from is settled before the field is.
    for name in sorted(spoken or {}, key=_hangs):
        said = spoken[name]
        field = _field_by_name(fields, name)
        if field is None:
            continue
        if field.get('hangs_on') and not _hang(env, script, field, kept):
            _said_of_the_owner(
                env, script, field, spoken, kept, labels, choices,
            )
            if not _hang(env, script, field, kept):
                continue
        if field['type'] == 'selection':
            value = _selection_value(env, script, field, said)
            if value is None:
                continue  # not one of its options: still owed, still asked
            kept[name] = value
            labels[name] = said
            continue
        if field['type'] not in _RELATIONS:
            kept[name], labels[name] = _store_open(env, field['type'], said)
            continue
        rows, more = candidates_for(env, field, said, model=model, label=label)
        if len(rows) == 1:
            kept[name] = rows[0]['id']
            labels[name] = rows[0]['name']
            continue
        kept.pop(name, None)
        labels.pop(name, None)
        choices.append({
            'field': name,
            'label': field['label'],
            'said': said,
            'rows': rows,
            'more': more,
        })
    quiet = _keep_hanging(env, script, kept, labels, choices)
    return kept, labels, choices + _lists_owed(script, kept, choices, quiet)


def _said_of_the_owner(env, script, field, spoken, kept, labels, choices):
    """«Acme» is three customers; «the one in Exampleton» says which.

    The words were said for the address, and there is no address without a
    customer. Added to what was said for the customer, they find both.
    """
    for above in field['hangs_on']:
        owner = _field_by_name(script.get('fields') or [], above)
        if owner is None or owner['type'] not in _RELATIONS or kept.get(above):
            continue
        said = ' '.join(
            part for part in (spoken.get(above), spoken[field['name']]) if part
        )
        rows, more = candidates_for(
            env, owner, said, model=script.get('model') or '',
            label=script.get('label') or '',
        )
        before = [one for one in choices if one['field'] == above]
        if not rows and before:
            continue
        for one in before:
            choices.remove(one)
        if len(rows) == 1:
            kept[above] = rows[0]['id']
            labels[above] = rows[0]['name']
            continue
        choices.append({
            'field': above, 'label': owner['label'], 'said': said,
            'rows': rows, 'more': more,
        })


def _lists_owed(script, values, choices, quiet=()):
    """Fields still owed whose whole answer fits on the screen.

    Saying a field is missing is only useful when the speaker knows what
    can go in it. A field with a handful of possible values already knows,
    and showing them is quicker to finish than another sentence.
    """
    asked = {choice['field'] for choice in choices}
    out = []
    for field in script.get('fields') or []:
        name = field['name']
        if name in asked or name in values or name in quiet:
            continue
        rows = field.get('choices') or []
        if not rows:
            continue
        # Whole. This is the field's own list, not what a search turned up:
        # there are thirty-three sources and thirty-three is the answer.
        out.append({
            'field': name,
            'label': field['label'],
            'said': '',
            'rows': rows,
            'more': False,
        })
    return out


def still_missing(script, values):
    """What the record cannot be created without, of what is asked."""
    from odoo.addons.pns_ai_mcp.utils.required_fields import FROM_FORM

    out = []
    for field in script.get('fields') or []:
        if field.get('locked'):
            continue
        if field['source'] == FROM_FORM:
            # The form asks for it; the ORM writes the record without it and
            # a person finishes it on screen, which beats dictating a picker.
            continue
        value = (values or {}).get(field['name'])
        if value in (None, '', False, []):
            out.append(field['name'])
    return out


def find_records(env, kind, said):
    """Records of this kind the spoken words could be about.

    What was said is split among the select script's fields, and every one
    that landed has to match (and, not or). The ones still worth talking
    about first, and the rest only when that finds nobody: what is usually
    meant is something from this week, and a list that opens with something
    from two years ago is read as a mistake.

    A sentence that names no field still looks the record up by the words
    it carries, so «Acme» without «customer» in front of it keeps working.
    """
    model = kind.model_name
    if not said or model not in env:
        return [], False
    fields = _find_fields(env, kind)
    spoken = _spoken_for_find(env, fields, said)
    if spoken:
        kept, _labels, choices = resolve(
            env, {'model': model, 'fields': fields}, {}, spoken,
        )
        domain = _and_domain(fields, kept, choices)
        if domain:
            return _search_kind(env, kind, domain)
    return _find_by_words(env, kind, said)


def _find_fields(env, kind):
    try:
        template = kind.template_for('list-select') or kind.template_for('edit')
    except Exception:
        return []
    try:
        asked = _asked_of(env, kind.model_name, template)
    except Exception:
        return []
    from odoo.addons.pns_secretary.utils.named_row import hangs_on

    for field in asked:
        spec = field.pop('__list__', {}) or {}
        # Looking a record up, an address is looked up like anything else.
        field['rows_from'] = (
            [] if hangs_on(spec.get('domain')) else spec.get('domain') or []
        )
        field['read_as'] = spec.get('reads') or ''
    return asked


def _spoken_for_find(env, fields, said):
    if not said or not fields:
        return {}
    from odoo.addons.pns_ai_mcp.utils.spoken_fields import split_sentence

    try:
        return split_sentence(
            env, fields, said,
            today=_today_iso(env),
            agent_code='pns_secretary',
        ) or {}
    except Exception:
        return {}


def _today_iso(env):
    try:
        from odoo import fields as odoo_fields

        return str(odoo_fields.Date.context_today(env['res.users']))
    except Exception:
        return None


def _and_domain(fields, values, choices=None):
    """Every spoken field at once. One miss, and it is not this record."""
    from odoo.addons.pns_secretary.utils.list_script import FROM, TO, day_after

    domain = []
    for name, value in (values or {}).items():
        if name in (FROM, TO):
            continue
        if name.startswith('__') or value in (None, '', False, []):
            continue
        field = _field_by_name(fields, name)
        if field is None:
            continue
        if field.get('type') in ('char', 'text'):
            domain.append((name, 'ilike', value))
        else:
            domain.append((name, '=', value))
    from_field = _field_by_name(fields, FROM)
    to_field = _field_by_name(fields, TO)
    when = (
        (from_field or {}).get('read_as')
        or (to_field or {}).get('read_as')
        or ''
    )
    when_type = (
        (from_field or {}).get('when_type')
        or (to_field or {}).get('when_type')
        or 'date'
    )
    if when and (values or {}).get(FROM):
        domain.append((when, '>=', values[FROM]))
    if when and (values or {}).get(TO):
        if when_type == 'datetime':
            domain.append((when, '<', day_after(values[TO])))
        else:
            domain.append((when, '<=', values[TO]))
    for choice in choices or []:
        ids = [
            row['id'] for row in (choice.get('rows') or []) if row.get('id')
        ]
        if ids:
            domain.append((choice['field'], 'in', ids))
    return domain


def _search_kind(env, kind, domain):
    Model = env[kind.model_name]
    cap = _cap(env, 'choices')
    for extra in (kind.open_domain(), []):
        try:
            found = Model.search(
                (extra or []) + list(domain),
                limit=(cap + 1) if cap else None,
            )
        except Exception:
            continue
        if not found:
            continue
        more = cap is not None and len(found) > cap
        shown = found[:cap] if cap else found
        return [
            {'id': rec.id, 'name': _named(rec)} for rec in shown
        ], more
    return [], False


def _find_by_words(env, kind, said):
    from odoo.addons.pns_ai_mcp.utils.name_affinity import search_by_affinity

    fields = _text_fields(env, kind.model_name)
    rows = []
    cap = _cap(env, 'choices')
    try:
        for domain in (kind.open_domain(), []):
            rows = search_by_affinity(
                env, kind.model_name, [said], fields=fields,
                domain=domain or None,
                limit=(cap + 1) if cap else None,
            ) or []
            if rows:
                break
    except Exception:
        return [], False
    more = cap is not None and len(rows) > cap
    shown = rows[:cap] if cap else rows
    return [
        {'id': row['id'], 'name': row['name']} for row in shown
    ], more


def _empty(value):
    return value in (None, '', False, [])


def changed(script, values):
    """What is actually different from what the record already says.

    A write that sets a field to what it already holds is a permission
    card asking for nothing, and a chatter line saying nothing happened.
    A column named in the closing line is the record's reference: it is
    shown, it is used to find it, and it is not written.

    The draft stores a clear by dropping the key. A missing key is that
    field emptied, measured against the last value on the record, not
    against a blank default. Any field, not one named here.
    """
    was = script.get('values') or {}
    values = values or {}
    locked = {
        field['name']
        for field in (script.get('fields') or [])
        if field.get('locked')
    }
    out = {}
    seen = set()
    for name, value in values.items():
        if name.startswith('__') or name in locked:
            continue
        seen.add(name)
        if was.get(name) == value:
            continue
        out[name] = value
    for name, previous in was.items():
        if name.startswith('__') or name in locked or name in seen:
            continue
        if _empty(previous):
            continue
        out[name] = False
    return out


def emptied_required(script, values):
    """Required lines the record had, which the draft has now dropped.

    Clearing one is not «nothing changed». The card still owes it, so the
    write is not proposed with the field empty.
    """
    was = script.get('values') or {}
    values = values or {}
    out = []
    for field in script.get('fields') or []:
        name = field.get('name')
        if not name or field.get('locked') or not field.get('required'):
            continue
        if _empty(was.get(name)):
            continue
        now = values[name] if name in values else False
        if _empty(now):
            out.append(name)
    return out


def as_steps(env, kind, values, record_id=None):
    """The draft as the plan the user is asked to authorise."""
    locked = set(_kept_on(kind)) if record_id else set()
    written = {}
    for name, value in (values or {}).items():
        if name.startswith('__') or name in locked:
            continue
        written[name] = value
    if record_id:
        # It already is of this kind; saying so again would rewrite what
        # tells it apart, and the number that came with it.
        return [{
            'op': 'write', 'model': kind.model_name,
            'ids': [record_id], 'values': written,
        }]
    return [{
        'op': 'create', 'model': kind.model_name,
        'values': dict(kind.fixed_values(), **written),
    }]


def _kept_on(kind):
    """Columns the closing line names, which a write must not touch."""
    from odoo.addons.pns_secretary.utils import placeholders

    try:
        template = kind.template_for('edit')
    except Exception:
        return ()
    return placeholders.kept_as_is(getattr(template, 'done_line', None) or '')
