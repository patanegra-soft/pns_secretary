# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""What the floating button can start, said by whoever owns the record.

A notice and an opportunity are the same idea everywhere, but which table
they land in and what tells one from the other is not: in one instance they
share a table and a subtype tells them apart, in another each has its own
model. Written into the phone, the app would be claiming it can create
something the database in front of it may not have.

So each one is a row, seeded by the module that owns the record. Install it
and the option appears; remove it and it goes. Nothing in Secretary names a
notice.

The row is the kind: its table, what tells it from its neighbour, and which
of them are still worth talking about. What gets *asked* is not here — that
is a script per job, in ``secretary.script.template``, where somebody can
read it and change the order without opening a Python file.
"""
import json
import logging

from odoo import api, fields, models

from odoo.addons.pns_base.utils.compat import ODOO_VERSION, check_access

from .secretary_script_template import (
    ADOPTED_KINDS,
    adopt_by_key,
    JOB_ADD,
    JOB_EDIT,
    JOB_LIST,
    JOB_LIST_SELECT,
    JOB_LIST_TABLE,
    join_words,
    protect_seed_xmlids,
    write_domain,
)

_logger = logging.getLogger(__name__)

#: What a model implements to say it can be started from the walkie.
#: Nameless on purpose: the walkie asks, whoever owns the record answers.
DRAFT_KINDS_HOOK = 'secretary_draft_kinds'

#: The script used to live here as JSON, one blob per thing it said. Odoo
#: leaves a dropped column in the table, and a fossil that still holds last
#: year's labels is read by the next person as the truth.
GONE_COLUMNS = (
    'labels_json',
    'heads_json',
    'lists_json',
    'aka_json',
    'more_json',
    'edit_json',
    'listing_json',
)


class SecretaryDraftKind(models.Model):
    _name = 'secretary.draft.kind'
    _description = 'Secretary quick create'
    _order = 'sequence, id'

    key = fields.Char(
        required=True,
        help='What the phone sends back when the option is tapped.',
    )
    name = fields.Char(required=True, translate=True)
    model_name = fields.Char(
        string='Model', required=True,
        help='The technical name of the record this creates.',
    )
    values_json = fields.Text(
        string='Fixed values',
        help='JSON the record is born with: what tells this kind from its '
             'neighbour when both land in the same model.',
    )
    open_json = fields.Text(
        string='Open records',
        help='JSON domain for the ones still worth talking about. Looked '
             'through first; the rest only when it finds nothing.',
    )
    template_ids = fields.One2many(
        'secretary.script.template', 'kind_id', string='Scripts',
    )
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)

    if ODOO_VERSION >= 19:
        _key_uniq = models.Constraint(
            'unique(key)',
            'That key is already taken.',
        )
    else:
        _sql_constraints = [
            ('key_uniq', 'unique(key)', 'That key is already taken.'),
        ]

    def init(self):
        """Drop the columns the script used to live in.

        Odoo 14 never runs ``migrations/3.1.*``, so a leftover folder would
        sit there doing nothing. This runs on the ``-u`` that removes them.
        """
        for column in GONE_COLUMNS:
            self.env.cr.execute(
                "SELECT 1 FROM information_schema.columns "
                "WHERE table_name = 'secretary_draft_kind' "
                "AND column_name = %s",
                (column,),
            )
            if self.env.cr.fetchone():
                self.env.cr.execute(
                    'ALTER TABLE secretary_draft_kind DROP COLUMN "%s"'
                    % column
                )
        super().init()
        # The two the button offers ship as records now. Point the ids at
        # the rows a hook already made, so the data file finds them
        # instead of tripping on the unique key, and leaves them alone.
        adopt_by_key(self, 'pns_secretary', ADOPTED_KINDS)
        protect_seed_xmlids(self.env)
        return True

    def _json_dict(self, raw):
        try:
            data = json.loads(raw or '{}')
        except ValueError:
            return {}
        return data if isinstance(data, dict) else {}

    def _json_list(self, raw):
        try:
            data = json.loads(raw or '[]')
        except ValueError:
            return []
        return data if isinstance(data, list) else []

    def fixed_values(self):
        """The values the kind is born with. A broken JSON is no values."""
        self.ensure_one()
        return self._json_dict(self.values_json)

    def open_domain(self):
        """The ones still worth talking about, when the owner says so."""
        self.ensure_one()
        return self._json_list(self.open_json)

    def script(self):
        """The one script of this kind, when the jobs have been folded."""
        self.ensure_one()
        return self.template_ids.filtered(
            lambda tpl: tpl.active and tpl.key == self.key
        )[:1]

    def template_for(self, job):
        """The script for this job, or an empty recordset.

        A folded kind has one script. The job is then which marks to read,
        and the same row answers every verb.
        """
        self.ensure_one()
        one = self.script()
        if one:
            return one
        return self.template_ids.filtered(
            lambda tpl: tpl.job == job and tpl.active
        )[:1]

    def script_of(self, record=None):
        """The script for a blank one, or for one that already exists."""
        return self.template_for(JOB_EDIT if record is not None else JOB_ADD)

    def headings(self):
        """``{new, edit, created, updated}``, when the owner says so.

        «New» and the name of the kind is right in English and right for
        half the words in Spanish. The other half is feminine —«Nuevo
        oportunidad», «el aviso creada»— and no rule the phone could hold
        knows which is which: gender belongs to the word, not to the app,
        and a table of words is exactly what does not go in the engine.
        Whoever named the record knows, and says the sentence whole.

        The two that close it take the reference: «Aviso %s creado con
        éxito».
        """
        self.ensure_one()
        one = self.script()
        if one:
            out = {}
            if one.heading_create:
                out['new'] = one.heading_create
            if one.heading_edit:
                out['edit'] = one.heading_edit
            if one.done_create:
                out['created'] = one.done_create
            if one.done_edit:
                out['updated'] = one.done_edit
            return out
        out = {}
        for job, said, done in (
            (JOB_ADD, 'new', 'created'),
            (JOB_EDIT, 'edit', 'updated'),
        ):
            template = self.template_for(job)
            if not template:
                continue
            if template.heading:
                out[said] = template.heading
            if template.done_line:
                out[done] = template.done_line
        return out

    def listing(self):
        """How this kind is listed, when its owner publishes one.

        Filter and table are two scripts. Joined here so the phone still
        gets one spec. Empty when either half is missing: a button that
        would open onto a blank card is not a button.
        """
        self.ensure_one()
        one = self.script()
        if one and one.is_unified():
            return one.listing_marked() or {}
        Template = self.env['secretary.script.template']
        spec = Template.listing_from_parts(
            self.template_for(JOB_LIST_SELECT),
            self.template_for(JOB_LIST_TABLE),
        )
        if spec:
            spec['heard'] = self._heard_from_edit(spec)
            return spec
        template = self.template_for(JOB_LIST)
        return template.listing() if template else {}

    def _heard_from_edit(self, spec):
        """Edit-script fields a list can hear, without growing the card.

        Free text stays out. A field the select script already asks is
        not repeated. What was said is shown later, from the values.
        """
        from ..utils.list_script import FROM, TO, hearable

        edit = self.script() or self.template_for(JOB_EDIT)
        if not edit or not self.model_name or self.model_name not in self.env:
            return []
        Model = self.env[self.model_name]
        taken = {FROM, TO}
        who = (spec or {}).get('who') or ''
        if who:
            taken.add(who)
        for filt in (spec or {}).get('filters') or []:
            name = filt.get('field')
            if name:
                taken.add(name)
        out = []
        for line in edit.line_ids:
            name = line.field_name or ''
            if not name or name in taken or name.startswith('__'):
                continue
            field = Model._fields.get(name)
            if field is None or not getattr(field, 'store', False):
                continue
            if not hearable(field.type):
                continue
            got = {}
            try:
                got = Model.fields_get([name]).get(name) or {}
            except Exception:
                got = {}
            item = {
                'field': name,
                'label': line.label or name,
                'also': line.words(),
                'type': field.type,
                'relation': getattr(field, 'comodel_name', None) or '',
                'reads': line.reads or '',
                'domain': line.rows_domain(),
                'many': field.type == 'many2many',
            }
            if field.type == 'selection':
                item['selection'] = list(got.get('selection') or [])
            out.append(item)
            taken.add(name)
        return out

    def is_usable(self):
        """Whether this instance can actually create what the row promises."""
        self.ensure_one()
        return bool(self.model_name) and self.model_name in self.env

    def to_backup(self):
        """This kind as plain data, so a wipe can put the table back."""
        from ..utils.script_backup import backup_langs, compact

        self.ensure_one()
        src = self.with_context(lang=False)
        out = compact({
            'key': src.key,
            'name': src.name or '',
            'model_name': src.model_name or '',
            'values_json': src.values_json or '',
            'open_json': src.open_json or '',
            'sequence': src.sequence,
            'active': src.active,
        })
        spoken = backup_langs(self)
        if spoken:
            out['langs'] = spoken
        return out

    @api.model
    def offered_to(self, user):
        """``[{key, label, make, edit, list}]`` for the phone: only what is real.

        No AI Writer → no scripts. The walkie writes through the same
        path MCP protects with ``group_ai_writer``; a button without that
        group would open a script that ends in a refusal. Odoo create /
        write / read on the model still gate each job.

        Names come from the catalogs. Chrome already asks ``pwa_lang``;
        this used to read ``kind.name`` on the request env, so an MCP
        user with no language got the English seed name.
        """
        from odoo.http import request

        from ..utils.pwa_ui import _code, pwa_lang

        if not user or not user.has_group('pns_ai_mcp.group_ai_writer'):
            return []
        http = request.httprequest if request else None
        lang = pwa_lang(self.env, http, user=user)
        phone = self.env(context=dict(self.env.context, lang=lang))
        out = []
        found = self.sudo().with_context(lang=lang).search([])
        # The script row is what gets dragged. Its sequence is the button
        # order. A kind with no script keeps its own number.
        found = sorted(found, key=lambda kind: (
            kind.script().sequence if kind.script() else kind.sequence,
            kind.id,
        ))
        for kind in found:
            if not kind.is_usable():
                continue
            Model = self.env[kind.model_name].with_user(user)
            rights = {}
            for right in ('create', 'write', 'read'):
                try:
                    check_access(Model, right)
                    rights[right] = True
                except Exception:
                    rights[right] = False
            button = ''
            if rights['read']:
                button = kind.listing().get('button') or ''
            # A job with no script is a button that opens onto nothing.
            can_add = rights['create'] and bool(
                (kind.script() or kind.template_for(JOB_ADD)).lines_for('create')
                if kind.script() else kind.template_for(JOB_ADD).asked_lines()
            )
            can_edit = rights['write'] and bool(
                (kind.script() or kind.template_for(JOB_EDIT)).lines_for('edit')
                if kind.script() else kind.template_for(JOB_EDIT).asked_lines()
            )
            if not can_add and not can_edit and not button:
                continue
            source = kind.with_context(lang=False).name or ''
            heads = kind.headings()
            out.append({
                'key': kind.key,
                'label': _code(phone, source) if source else (kind.name or ''),
                # So the phone can tell whether the record it last wrote is
                # one of these, without knowing what any of them are.
                'model': kind.model_name,
                'make': can_add,
                'edit': can_edit,
                'list': button,
                'add_said': heads.get('new') or '',
                'edit_said': heads.get('edit') or '',
            })
        return out

    @api.model
    def by_key(self, key):
        if not key:
            return self.browse()
        return self.sudo().search([('key', '=', key)], limit=1)

    def _register_hook(self):
        """Ask once everything is loaded, which is the only safe moment.

        Asked from a data file, the answer depends on the order Odoo loads
        modules in: this one does not depend on whoever owns the records, so
        it loads first and nobody has published anything yet. Here every
        module is in, whatever the update was, and the answer is the same.

        New code copied over a database not updated yet reads columns that
        are not there. The savepoint keeps that error here: without it the
        whole transaction is lost and Odoo does not open the database.
        """
        try:
            with self.env.cr.savepoint():
                self._refresh_from_models()
        except Exception:  # pragma: no cover - never worth a failed boot
            _logger.warning(
                'Secretary: could not refresh quick creates', exc_info=True,
            )
        return super()._register_hook()

    @api.model
    def _refresh_from_models(self, force_keys=None):
        """Ask every model what it can start, and leave the list saying that.

        Asked rather than seeded from each side: a module that publishes
        into a walkie that is not installed yet publishes into nothing and
        goes quiet, and the option is missing for no visible reason.

        ``force_keys`` is ``{(kind key, job)}`` and is the only way a script
        somebody edited gets overwritten. It comes from a button.
        """
        published = {}
        for model_name in sorted(self.env.registry.models):
            Model = self.env.get(model_name)
            hook = getattr(Model, DRAFT_KINDS_HOOK, None)
            if not callable(hook):
                continue
            try:
                offered = hook() or []
            except Exception:
                _logger.warning(
                    'Secretary: %s could not say what it creates',
                    model_name, exc_info=True,
                )
                continue
            for kind in offered:
                key = (kind or {}).get('key')
                if not key or key in published:
                    continue
                published[key] = dict(
                    kind, model=kind.get('model') or model_name,
                )
        Kind = self.sudo()
        for key, said in published.items():
            row = Kind.search([('key', '=', key)], limit=1)
            written = {
                'name': said.get('name') or key,
                'model_name': said['model'],
                'values_json': json.dumps(said.get('values') or {}),
                'open_json': json.dumps(said.get('open') or []),
                'sequence': said.get('sequence') or 10,
            }
            if not row:
                row = Kind.create(dict(written, key=key))
            elif any(row[name] != value for name, value in written.items()):
                # Only when it really changed: this runs on every boot.
                row.write(written)
            row._seed_scripts(said, force_keys=force_keys)
        # Nobody publishes it any more: the module that did is gone, and an
        # option that creates nothing is worse than no option. A kind that
        # came from a data file is not one of those: it has an external id
        # and the module that shipped it is still here.
        loose = Kind.search([('key', 'not in', list(published.keys()))])
        stale = loose.filtered(lambda kind: not kind._came_from_a_data_file())
        if stale:
            stale.unlink()
        self.env['secretary.script.template'].sudo().take_published_lines()
        return True

    def _came_from_a_data_file(self):
        """Whether a module declared this row, rather than a hook making it."""
        self.ensure_one()
        return bool(self.env['ir.model.data'].sudo().search_count([
            ('model', '=', self._name), ('res_id', '=', self.id),
        ]))

    def _seed_scripts(self, said, force_keys=None):
        """Start off one script per job, and never take one back.

        The seed writes a script the first time and then leaves it alone.
        It cannot tell an edit from a mistake, and it runs on every boot,
        so anything it overwrites is work that vanishes with nobody to ask.

        What it publishes today is written down next to the script, and the
        screen says the two differ. Redoing it is a button.
        """
        self.ensure_one()
        Template = self.env['secretary.script.template'].sudo()
        forced = set(force_keys or ())
        wanted = {
            JOB_ADD: self._seeded_add(said),
            JOB_EDIT: self._seeded_edit(said),
            JOB_LIST_SELECT: self._seeded_list_select(said),
            JOB_LIST_TABLE: self._seeded_list_table(said),
        }
        for job, spec in wanted.items():
            row = Template.search([
                ('kind_id', '=', self.id), ('job', '=', job),
            ], limit=1)
            if spec is None:
                # The owner stopped publishing this job. The script still
                # works and somebody may be using it: it is theirs to
                # retire, not ours to delete behind their back.
                continue
            stamp = Template.print_of(spec['print'])
            if not row:
                Template.create(dict(
                    spec['values'],
                    key='%s-%s' % (self.key, job),
                    kind_id=self.id,
                    job=job,
                    seeded=True,
                    seed_print=stamp,
                ))
                continue
            if (self.key, job) in forced:
                row.line_ids.unlink()
                row.write(dict(
                    spec['values'],
                    seeded=True,
                    seed_print=stamp,
                    seed_print_now=False,
                ))
                continue
            # Only ever a note. Same as it was born: nothing to say.
            note = False if row.seed_print == stamp else stamp
            if row.seed_print_now != note:
                row.write({'seed_print_now': note})

    def _line(self, order, name, label='', aka=(), required=False, spec=None):
        spec = spec or {}
        return (0, 0, {
            'sequence': order,
            'field_name': name,
            'label': label or '',
            'aka': join_words(aka),
            'required': required,
            'role': 'ask',
            'domain': write_domain(spec.get('domain')),
            'reads': spec.get('reads') or '',
        })

    def _seeded_add(self, said):
        """The create script: what the model demands, then what is offered.

        Worked out here and written down, instead of worked out again on
        every card. What was invisible becomes a list with an order, and
        the order is the order it gets asked in.
        """
        from odoo.addons.pns_ai_mcp.utils import required_fields

        model = said['model']
        if model not in self.env:
            return None
        fixed = said.get('values') or {}
        named = said.get('labels') or {}
        words = said.get('aka') or {}
        lists = said.get('lists') or {}
        lines = []
        seen = []
        for field in required_fields.fields_wanted(self.env, model, fixed):
            name = field['name']
            if name in fixed or name in seen:
                continue
            seen.append(name)
            lines.append(self._line(
                len(seen) * 10, name, named.get(name), words.get(name),
                # What only the form asks for is offered, never owed: the
                # ORM writes the record without it and somebody finishes
                # it on screen, which beats dictating a picker.
                required=field['source'] != required_fields.FROM_FORM,
                spec=lists.get(name),
            ))
        # Nothing demands these, and they are said out loud anyway.
        for name in said.get('more') or []:
            if name in seen or name in fixed:
                continue
            seen.append(name)
            lines.append(self._line(
                len(seen) * 10, name, named.get(name), words.get(name),
                required=False, spec=lists.get(name),
            ))
        if not lines:
            return None
        heads = said.get('heads') or {}
        return {
            'print': [said.get('labels'), said.get('aka'), said.get('lists'),
                      said.get('more'), heads, fixed, seen],
            'values': {
                'heading': heads.get('new') or '',
                'done_line': heads.get('created') or '',
                'line_ids': lines,
            },
        }

    def _seeded_edit(self, said):
        """The change script: only what is usually said about one that exists.

        An existing record is not a blank one. Asking for the customer and
        the day again is dictating the record twice.
        """
        model = said['model']
        if model not in self.env:
            return None
        names = [name for name in (said.get('edit') or []) if name]
        if not names:
            return None
        named = said.get('labels') or {}
        words = said.get('aka') or {}
        lists = said.get('lists') or {}
        heads = said.get('heads') or {}
        return {
            'print': [names, said.get('labels'), said.get('aka'),
                      said.get('lists'), heads],
            'values': {
                'heading': heads.get('edit') or '',
                'done_line': heads.get('updated') or '',
                'line_ids': [
                    self._line(
                        (index + 1) * 10, name, named.get(name),
                        words.get(name), required=False,
                        spec=lists.get(name),
                    )
                    for index, name in enumerate(names)
                ],
            },
        }

    def _seeded_list_select(self, said):
        """The filter: who, the two days, and the words that mean everyone."""
        from ..utils.list_script import EVERYONE, FROM, TO

        spec = said.get('listing') or {}
        if not spec.get('who') or not spec.get('when'):
            return None
        words = said.get('aka') or {}
        who = spec['who']
        when = spec['when']
        return {
            'print': [spec.get('who'), spec.get('when'), spec.get('ask')],
            'values': {
                'heading': spec.get('ask') or '',
                'line_ids': [
                    (0, 0, {
                        'sequence': 10,
                        'field_name': who,
                        'label': spec.get('who_label') or '',
                        'aka': join_words(words.get(who)),
                        'default_value': '{user}',
                    }),
                    (0, 0, {
                        'sequence': 20,
                        'field_name': FROM,
                        'label': spec.get('from_label') or '',
                        'aka': join_words(spec.get('from_also')),
                        'reads': when,
                    }),
                    (0, 0, {
                        'sequence': 30,
                        'field_name': TO,
                        'label': spec.get('to_label') or '',
                        'aka': join_words(spec.get('to_also')),
                        'reads': when,
                    }),
                    (0, 0, {
                        'sequence': 40,
                        'field_name': EVERYONE,
                        'label': '',
                        'aka': join_words(spec.get('everyone')),
                    }),
                ],
            },
        }

    def _seeded_list_table(self, said):
        """The table: the columns it shows, in order. The first is the record."""
        spec = said.get('listing') or {}
        columns = spec.get('columns') or []
        if not spec.get('when') or not columns:
            return None
        lines = []
        for index, col in enumerate(columns):
            if not isinstance(col, dict) or not col.get('field'):
                continue
            lines.append((0, 0, {
                'field_name': col['field'],
                'label': col.get('label') or col['field'],
                'reads': col.get('reads') or '',
                'sequence': (index + 1) * 10,
            }))
        if not lines:
            return None
        return {
            'print': [spec.get('columns')],
            'values': {
                'heading': spec.get('button') or '',
                'line_ids': lines,
            },
        }
