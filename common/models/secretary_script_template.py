# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""The script of one job, as rows somebody can read and change.

A kind of record is one thing; what gets asked about it is three: creating
one from nothing, changing one that exists, and listing the ones that are
already there. They used to live squeezed into the same row as JSON, each
with a shape of its own — the create script was not even a list, it was
worked out on the fly — so nobody could see what the phone was going to ask
until it asked it.

Here each job is a template with its lines, in the order they are asked.
A line says which column it is, what it is called out loud, the other words
it goes by, and whether the record is owed it.

The seed file is the source of what the phone asks. Edited here afterwards.
The seed only writes again when what it publishes has actually changed, so
an order fixed by hand on a Tuesday is still fixed on Wednesday.
"""
import ast
import hashlib
import json
import logging

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

from odoo.addons.pns_ai_mcp.utils.import_export_guard import ensure_ai_admin
from odoo.addons.pns_base.utils.compat import ODOO_VERSION

_logger = logging.getLogger(__name__)

#: The three jobs. A kind that cannot do one of them simply has no template
#: for it, and the button for it is not offered.
JOB_ADD = 'add'
JOB_EDIT = 'edit'
JOB_LIST = 'list'
JOB_LIST_SELECT = 'list-select'
JOB_LIST_TABLE = 'list-table'

#: What separates one spoken name of a field from the next. A word, not a
#: sentence: nothing anybody calls a field has one of these in it.
AKA_SEP = '|'

#: What a model may still answer so Restore can de-duplicate a leftover
#: published copy. It never creates a question the plantilla did not ask.
SCRIPT_LINES_HOOK = 'secretary_script_lines'

#: External id in the seed, and the key of the row a hook used to build.
#: Named and finite: this is one upgrade, not a rule about names.
ADOPTED = {
    'tpl_notice_add': 'notice-add',
    'tpl_notice_edit': 'notice-edit',
    'tpl_notice_select': 'notice-select',
    'tpl_notice_list_table': 'notice-list',
    'tpl_opportunity_add': 'opportunity-add',
    'tpl_opportunity_edit': 'opportunity-edit',
    'tpl_opportunity_select': 'opportunity-select',
    'tpl_opportunity_list_table': 'opportunity-list',
}

#: The salesperson filter. The one-row list used to occupy ``notice-list``;
#: that name is the table script now, so it is not in this list.
GONE_TEMPLATES = (
    'notice-list-select',
    'opportunity-list-select',
)

#: Live rows still called ``*-list-table``. Same script, shorter key.
RENAMED_KEYS = {
    'notice-list-table': 'notice-list',
    'opportunity-list-table': 'opportunity-list',
}

#: Form title used to be a third copy of key and heading. Odoo 14 does
#: not drop the column because a field left the model.
GONE_COLUMNS = (
    'name',
)

#: Factory lists used to bound ``date_deadline``. A year with almost no
#: closing day filled in looked like a one-row table. The seed already
#: reads ``create_date``; the file is noupdate, so this pass still
#: reaches a live row that never got Restore.
FACTORY_LIST_SELECT = (
    'notice-select',
    'opportunity-select',
)

#: Same, for the two the button offers.
ADOPTED_KINDS = {
    'kind_notice': 'notice',
    'kind_opportunity': 'opportunity',
}


def split_words(raw):
    """``'avería | incidencia'`` as a list. Empty in, empty out."""
    return [
        word.strip() for word in (raw or '').split(AKA_SEP) if word.strip()
    ]


def join_words(words):
    """A string is one spoken line, not a list of letters.

    Hooks publish ``'área de negocio | negocio'``. Iterating that as a
    sequence wrote ``á | r | e | a`` onto the row.
    """
    if isinstance(words, str):
        words = [part.strip() for part in words.split(AKA_SEP) if part.strip()]
    return (' %s ' % AKA_SEP).join(
        str(word).strip() for word in (words or []) if str(word).strip()
    )


def adopt_by_key(model, module, pairs):
    """Give rows that already exist the external id the seed will use.

    ``pairs`` is ``{external id: key}``. Run before the data file loads,
    it turns what would be a create —and a trip on the unique key— into a
    find. The file is noupdate, so the next ``-u`` leaves the row alone.
    Restore writes through the ORM and does not look at this flag.
    """
    Data = model.env['ir.model.data'].sudo()
    for name, key in pairs.items():
        row = model.sudo().search([('key', '=', key)], limit=1)
        if not row:
            continue
        if Data.search_count([('module', '=', module), ('name', '=', name)]):
            continue
        Data.create({
            'module': module,
            'name': name,
            'model': model._name,
            'res_id': row.id,
            'noupdate': True,
        })
    return True


SEED_MODELS = (
    'secretary.draft.kind',
    'secretary.script.template',
    'secretary.script.template.line',
)


def rename_factory_list_keys(env):
    """The table scripts are ``notice-list``, not ``notice-list-table``.

    Same row, same xmlid, same columns. The file is noupdate, so a ``-u``
    would leave the long key on a live row forever.
    """
    Template = env['secretary.script.template'].sudo()
    Data = env['ir.model.data'].sudo()
    Line = env['secretary.script.template.line'].sudo()
    for old, new in RENAMED_KEYS.items():
        row = Template.search([('key', '=', old)], limit=1)
        if not row:
            continue
        clash = Template.search([('key', '=', new)], limit=1)
        if clash:
            lines = Line.search([('template_id', 'in', clash.ids)])
            Data.search([
                '|',
                '&', ('model', '=', Template._name),
                ('res_id', 'in', clash.ids),
                '&', ('model', '=', Line._name),
                ('res_id', 'in', lines.ids or [0]),
            ]).unlink()
            clash.unlink()
        row.write({'key': new})
    return True


def move_factory_list_when_to_created(env):
    """Lists bound closing day. Empty closing hid almost every row.

    The seed already says ``create_date``. The file is noupdate, so a
    ``-u`` would leave a live row on ``date_deadline``. This writes the
    factory lists whenever they still say closing day: a Restore of an
    old dump must not leave the one-row table for good. A flag that ran
    once did exactly that — the next Restore put closing day back and
    nothing ever moved it again.
    """
    Template = env['secretary.script.template'].sudo()
    Line = env['secretary.script.template.line'].sudo()
    tpls = Template.search([('key', 'in', list(FACTORY_LIST_SELECT))])
    lines = Line.search([
        ('template_id', 'in', tpls.ids),
        ('field_name', 'in', ('__from__', '__to__')),
        ('reads', '=', 'date_deadline'),
    ])
    if lines:
        lines.write({'reads': 'create_date'})
    return True


def protect_seed_xmlids(env, module='pns_secretary'):
    """A ``-u`` must not overwrite a script somebody edited.

    The factory file is noupdate=1. Rows that already have an xmlid from
    an older load still say noupdate=0; flip those so the next upgrade
    leaves them alone. Restore writes through the ORM and ignores this.
    """
    Data = env['ir.model.data'].sudo()
    rows = Data.search([
        ('module', '=', module),
        ('model', 'in', list(SEED_MODELS)),
        ('noupdate', '=', False),
    ])
    if rows:
        rows.write({'noupdate': True})
    return True


def promote_translated_chars(model):
    """Odoo 19 stores translated Char as jsonb. Adding ``translate=True``
    does not rewrite a varchar column, and the first read of it dies on
    ``->>'en_US'``. Odoo 14 keeps varchar and ``ir.translation``: those
    stay. ``{user}`` is a token, not JSON, so the old text is wrapped,
    never cast.
    """
    if model is None:
        return
    cr = model.env.cr
    table = model._table
    for name, field in model._fields.items():
        if not getattr(field, 'translate', False) or not field.store:
            continue
        want = getattr(field, 'column_type', None) or (None, None)
        sql = want[0] if isinstance(want, (tuple, list)) else want
        if sql not in ('jsonb', 'json'):
            continue
        cr.execute(
            "SELECT udt_name FROM information_schema.columns "
            "WHERE table_name = %s AND column_name = %s",
            (table, name),
        )
        row = cr.fetchone()
        if not row or row[0] in ('json', 'jsonb'):
            continue
        cr.execute(
            'ALTER TABLE "%s" ALTER COLUMN "%s" TYPE jsonb '
            "USING CASE WHEN \"%s\" IS NULL OR btrim(\"%s\"::text) = '' "
            "THEN NULL ELSE jsonb_build_object('en_US', \"%s\"::text) END"
            % (table, name, name, name, name)
        )
        _logger.info(
            'Secretary: %s.%s is jsonb now (it was still %s)',
            table, name, row[0],
        )
    flush = getattr(model, 'invalidate_model', None) or getattr(
        model, 'invalidate_cache', None,
    )
    if callable(flush):
        flush()
    return True


def read_domain(raw):
    """A domain written either way, as a list. Unreadable reads as empty.

    Two dialects reach this field and both are right. Odoo's expression
    builder writes Python —``[("parent_id", "=", False)]``, tuples and a
    capital False— and a backup file writes JSON, where the same thing is
    ``[["parent_id", "=", false]]``. Neither parser reads the other's, so
    accepting one alone silently drops what the other wrote.
    """
    text = (raw or '').strip()
    if not text:
        return []
    for parse in (json.loads, ast.literal_eval):
        try:
            data = parse(text)
        except (ValueError, SyntaxError, TypeError):
            continue
        if isinstance(data, (list, tuple)):
            return [
                list(bit) if isinstance(bit, tuple) else bit for bit in data
            ]
    return []


def write_domain(domain):
    """A domain as Odoo writes one, which is what its builder hands out.

    The seed used to write JSON here. It reads the same, but somebody
    comparing the seeded line against what they just pasted out of the
    expression builder saw two different things and had to wonder which
    of the two the field wanted.
    """
    if not domain:
        return ''
    return repr([
        tuple(bit) if isinstance(bit, (list, tuple)) else bit
        for bit in domain
    ])


class SecretaryScriptTemplate(models.Model):
    _name = 'secretary.script.template'
    _description = 'Secretary script template'
    _rec_name = 'key'
    _order = 'sequence, id'

    key = fields.Char(
        string='Key',
        required=True,
        help='Its name for the seed. The kind it belongs to is the link '
             'beside it, never this text split on a dash.',
    )
    kind_id = fields.Many2one(
        'secretary.draft.kind', string='Kind', required=True,
        ondelete='cascade',
    )
    model_name = fields.Char(
        string='Model', related='kind_id.model_name', readonly=True,
    )
    job = fields.Selection(
        [
            (JOB_ADD, 'Create one'),
            (JOB_EDIT, 'Change one'),
            (JOB_LIST, 'List them'),
            (JOB_LIST_SELECT, 'Filter them'),
            (JOB_LIST_TABLE, 'Show them'),
        ],
        string='Action',
        required=True,
    )
    # Everything a person hears or reads is translated, because a walkie
    # in another language is the same script in other words. English is
    # what the seed ships; the catalogs carry the rest.
    heading = fields.Char(
        translate=True,
        help='What the card says on top. On a list it is also what is read '
             'out loud when it opens.',
    )
    done_line = fields.Char(
        string='Closing line', translate=True,
        help='Said when it is over. Name the field the reference is in, in '
             'braces: «{sequence_code} created». If the reference does not '
             'say what it is, put the word in front: «Notice {sequence_code} '
             'created».',
    )
    heading_create = fields.Char(
        string='Create heading', translate=True,
        help='What the card says when a new record is being dictated.',
    )
    heading_edit = fields.Char(
        string='Change heading', translate=True,
        help='What the card says when a record that already exists is open.',
    )
    heading_search = fields.Char(
        string='Filter heading', translate=True,
        help='What the card says when the list is being filtered.',
    )
    done_create = fields.Char(
        string='Created line', translate=True,
        help='Said when a new record has been written.',
    )
    done_edit = fields.Char(
        string='Updated line', translate=True,
        help='Said when a record that already existed has been written.',
    )
    button = fields.Char(
        translate=True,
        help='The word on the floating button. Lists only: creating and '
             'changing are named after the kind.',
    )
    who_field = fields.Char(
        string='Who', help='Lists only: the column a person is filtered by.',
    )
    who_label = fields.Char(string='Who, spoken as', translate=True)
    who_aka = fields.Char(string='Other words for who', translate=True)
    when_field = fields.Char(
        string='Day', help='Lists only: the column the two dates bound.',
    )
    from_label = fields.Char(string='From, spoken as', translate=True)
    to_label = fields.Char(string='To, spoken as', translate=True)
    from_aka = fields.Char(string='Other words for from', translate=True)
    to_aka = fields.Char(string='Other words for to', translate=True)
    everyone_aka = fields.Char(
        string='Words that mean everyone', translate=True,
        help='Lists only: said, the filter stops naming anybody. Everyone '
             'is the absence of a who, not a list of every name.',
    )
    line_ids = fields.One2many(
        'secretary.script.template.line', 'template_id', string='Fields',
        copy=True,
    )
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    seeded = fields.Boolean(
        readonly=True,
        help='Started off by the module that owns the record. From then on '
             'this script is what counts: the module can offer to redo it, '
             'never redo it on its own.',
    )
    seed_print = fields.Char(
        string='Seed fingerprint', readonly=True, copy=False,
        help='What the owner published when this script was started off.',
    )
    seed_print_now = fields.Char(
        string='Published now', readonly=True, copy=False,
        help='What the owner publishes today, when it is no longer the '
             'same. Written down and nothing else: redoing the script is '
             'asked for, never done on the way past.',
    )
    seed_is_stale = fields.Boolean(
        string='The module says something else',
        compute='_compute_seed_is_stale',
    )
    starts_as_legend = fields.Text(
        string='Brace codes', compute='_compute_starts_as_legend',
        help='Filled in by the server. A default on a field, or a column '
             'of the record on the closing line.',
    )

    if ODOO_VERSION >= 19:
        _key_uniq = models.Constraint(
            'unique(key)',
            'That template key is already taken.',
        )
        _job_uniq = models.Constraint(
            'unique(kind_id, job)',
            'That kind already has a template for this job.',
        )
    else:
        _sql_constraints = [
            ('key_uniq', 'unique(key)', 'That template key is already taken.'),
            (
                'job_uniq', 'unique(kind_id, job)',
                'That kind already has a template for this job.',
            ),
        ]

    def write(self, vals):
        res = super().write(vals)
        if 'sequence' not in vals:
            return res
        for tpl in self:
            kind = tpl.kind_id
            if not kind or tpl.key != kind.key:
                continue
            if kind.sequence != tpl.sequence:
                kind.sudo().write({'sequence': tpl.sequence})
        return res

    def _take_kind_order_once(self):
        """A script still on 10 takes the place its kind was given.

        Dragging writes another number. That one is left alone, including
        on the next ``-u``.
        """
        for tpl in self.sudo().search([]):
            kind = tpl.kind_id
            if not kind or tpl.key != kind.key:
                continue
            if tpl.sequence != 10 or kind.sequence in (10, 0, False):
                continue
            tpl.write({'sequence': kind.sequence})

    def init(self):
        """Hand the rows a hook already made over to the data file.

        The scripts used to be built by asking every model; they ship as
        records now. Loading that file over a database that already has
        them would either duplicate them or trip on the unique key, and
        what it would throw away is an order somebody fixed by hand.

        So the external ids are pointed at the rows that are already here,
        by key, before the file loads. Odoo then updates them instead of
        creating anything. This lives here and not in ``migrations/``
        because Odoo 14 never runs a three-part leftover.
        """
        super().init()
        for column in GONE_COLUMNS:
            self.env.cr.execute(
                "SELECT 1 FROM information_schema.columns "
                "WHERE table_name = 'secretary_script_template' "
                "AND column_name = %s",
                (column,),
            )
            if self.env.cr.fetchone():
                self.env.cr.execute(
                    'ALTER TABLE secretary_script_template DROP COLUMN "%s"'
                    % column
                )
        self.drop_gone_templates()
        rename_factory_list_keys(self.env)
        move_factory_list_when_to_created(self.env)
        adopt_by_key(self, 'pns_secretary', ADOPTED)
        protect_seed_xmlids(self.env)
        self._take_kind_order_once()
        # A Char that just grew translate=True is still varchar on Odoo 19
        # until this runs. Painting the catalog reads it as jsonb.
        for name in SEED_MODELS:
            promote_translated_chars(self.env.get(name))
        # Catalogs are Language → Reload, or Restore. Doing it here races
        # the ``-u`` that is already loading the ``.po`` and aborts the
        # whole registry.

    def _compute_starts_as_legend(self):
        """Written out from the one list of them, so it cannot go stale.

        Spelled out on screen it would be a second copy: the day a word is
        added, half the screens would say so and half would not. A column
        named on this script's closing line is listed under them, from
        that sentence, not from a second inventory.
        """
        from ..utils.placeholders import kept_as_is, legend

        said = legend(lambda text: _(text))
        note = _('record column on the closing line')
        for tpl in self:
            extra = [
                '{%s}  %s' % (name, note)
                for name in kept_as_is(tpl.done_line)
            ]
            tpl.starts_as_legend = '\n'.join([said] + extra)

    @api.depends('seed_print', 'seed_print_now')
    def _compute_seed_is_stale(self):
        for tpl in self:
            tpl.seed_is_stale = bool(
                tpl.seed_print_now and tpl.seed_print_now != tpl.seed_print
            )

    @api.model
    def drop_gone_templates(self):
        """The old one-row list and the salesperson filter are gone."""
        ensure_ai_admin(self.env)
        gone = self.sudo().search([('key', 'in', list(GONE_TEMPLATES))])
        if not gone:
            return True
        Data = self.env['ir.model.data'].sudo()
        Line = self.env['secretary.script.template.line'].sudo()
        lines = Line.search([('template_id', 'in', gone.ids)])
        Data.search([
            '|',
            '&', ('model', '=', self._name), ('res_id', 'in', gone.ids),
            '&', ('model', '=', Line._name),
            ('res_id', 'in', lines.ids or [0]),
        ]).unlink()
        gone.unlink()
        return True

    @api.constrains('job', 'line_ids')
    def _check_a_list_says_what_it_filters(self):
        """A filter with no day would open onto a blank card."""
        if self.env.context.get('secretary_import'):
            return
        from ..utils.list_script import FROM, TO

        for tpl in self:
            if tpl.job != JOB_LIST_SELECT:
                continue
            if not tpl.line_ids:
                continue
            names = {line.field_name for line in tpl.line_ids}
            if FROM not in names or TO not in names:
                raise ValidationError(_(
                    'A filter needs the start day and the end day.'
                ))

    @api.constrains('line_ids', 'job')
    def _check_the_record_can_be_born(self):
        """What the ORM refuses to write empty has to be on the script.

        Left off, the card fills in, the plan goes out and the create is
        refused — and by then the user has dictated the whole thing. The
        line may well say it is not required: asked and not owed is a
        decision. Never asked at all is a card that cannot end.
        """
        if self.env.context.get('secretary_import'):
            return
        for tpl in self:
            if tpl.job != JOB_ADD or not tpl.kind_id:
                continue
            # A script with no lines yet is one being built, by the seed
            # loading its records one at a time or by somebody who just
            # pressed New. It asks for nothing, so it promises nothing.
            if not tpl.line_ids:
                continue
            missing = tpl._orm_demands_but_nobody_asks()
            if missing:
                raise ValidationError(_(
                    'This model will not write a record without %s, and '
                    'the script never asks for it.'
                ) % ', '.join(sorted(missing)))

    def _orm_demands_but_nobody_asks(self):
        """Columns the ORM will not leave empty and no line covers."""
        self.ensure_one()
        model = self.kind_id.model_name
        if not model or model not in self.env:
            return []
        born_with = set(self.kind_id.fixed_values())
        asked = {line.field_name for line in self.line_ids}
        out = []
        for name, field in self.env[model]._fields.items():
            if not getattr(field, 'required', False):
                continue
            if not getattr(field, 'store', False):
                continue
            if getattr(field, 'compute', None) or getattr(field, 'related', None):
                continue
            if name in born_with or name in asked:
                continue
            # A default fills it on its own, so nobody has to say it.
            if field.default is not None:
                continue
            out.append(name)
        return out

    def lines_for(self, mode):
        """Which lines a verb uses, in the order they are written.

        Creating skips keys and lines that are only a search bound.
        Changing and the table show every line that belongs on the card.
        Listing asks only the lines marked for search.
        """
        self.ensure_one()
        rows = self.line_ids
        if mode == 'search':
            return rows.filtered(lambda line: line.in_search)
        if mode == 'edit':
            return rows.filtered(lambda line: line.on_record)
        return rows.filtered(lambda line: line.on_record and not line.is_key)

    def is_unified(self):
        """One script for the kind, instead of one per verb."""
        self.ensure_one()
        return bool(self.heading_create or self.heading_search)

    def asked_lines(self):
        """The lines that are questions, in the order they are asked.

        Answers for no template at all too: a job nobody published is a
        button that is simply not offered, not an error.
        """
        if self and self[:1].is_unified():
            return self[:1].lines_for('create')
        return self.line_ids.filtered(lambda line: line.role == 'ask')

    def columns(self):
        """A list's columns, as the table builder wants them.

        A table script is all columns, in order; the first cell is the
        record. A leftover one-row list still marks columns with role.
        """
        self.ensure_one()
        rows = self.line_ids
        table = self.is_unified() or self.job == JOB_LIST_TABLE
        if self.is_unified():
            rows = rows.filtered(lambda row: row.on_record)
        elif not table:
            rows = rows.filtered(lambda row: row.role == 'column')
        out = []
        for index, line in enumerate(rows):
            out.append({
                'field': line.field_name,
                'label': line.label or line.field_name,
                'reads': line.reads or '',
                'link': True if table and index == 0 else bool(line.is_link),
            })
        return out

    def listing_marked(self):
        """Filter and table from the marks on this one script."""
        from ..utils.list_script import EVERYONE, FROM, TO

        self.ensure_one()
        columns = self.columns()
        if not columns:
            return {}
        from_line = to_line = None
        extra = []
        Model = None
        model_name = self.kind_id.model_name or ''
        if model_name and model_name in self.env:
            Model = self.env[model_name]
        for line in self.lines_for('search'):
            name = line.field_name or ''
            if name == FROM:
                from_line = line
            elif name == TO:
                to_line = line
            elif name == EVERYONE or not name:
                continue
            else:
                field = Model._fields.get(name) if Model is not None else None
                if Model is not None and name not in Model._fields:
                    continue
                extra.append({
                    'field': name,
                    'label': line.label or name,
                    'also': split_words(line.aka),
                    'type': field.type if field is not None else 'char',
                    'relation': (
                        getattr(field, 'comodel_name', None) or ''
                        if field is not None else ''
                    ),
                    'reads': line.reads or '',
                    'domain': line.rows_domain() if hasattr(line, 'rows_domain') else [],
                    'listable': bool(line.listable),
                    'many': False,
                })
        if not from_line or not to_line:
            return {}
        when = (from_line.reads or to_line.reads or '').strip()
        if not when:
            return {}
        kind = self.kind_id
        return {
            'button': (kind.name if kind else '') or self.heading or '',
            'ask': self.heading_search or self.heading or '',
            'when': when,
            'from_label': from_line.label or '',
            'to_label': to_line.label or '',
            'from_also': split_words(from_line.aka),
            'to_also': split_words(to_line.aka),
            'everyone': [],
            'filters': extra,
            'columns': columns,
        }

    @api.model
    def fold_kind_scripts(self):
        """One script per kind. The four jobs become marks on its lines.

        Runs on ``-u``. The seed is noupdate, so it does not rewrite the
        rows a person already has. Odoo 14 does not run a three-part
        leftover, so this is the step that does.
        """
        ensure_ai_admin(self.env)
        from ..utils.list_script import FROM, TO

        Kind = self.env['secretary.draft.kind'].sudo()
        search_heads = {
            'notice': ('Filter notices', 'Filtrar avisos'),
            'opportunity': ('Filter opportunities', 'Filtrar oportunidades'),
        }
        folded = 0
        for kind in Kind.search([]):
            tpls = self.sudo().search([('kind_id', '=', kind.id)])
            if tpls.filtered(lambda tpl: tpl.key == kind.key):
                continue
            edit = tpls.filtered(lambda tpl: tpl.job == 'edit')[:1]
            add = tpls.filtered(lambda tpl: tpl.job == 'add')[:1]
            select = tpls.filtered(lambda tpl: tpl.job == 'list-select')[:1]
            keeper = edit or add
            if not keeper:
                continue
            search_names = set()
            Line = self.env['secretary.script.template.line'].sudo()
            bounds = Line.browse()
            if select:
                for line in select.line_ids:
                    name = line.field_name or ''
                    if name in (FROM, TO):
                        bounds |= line
                    elif name:
                        search_names.add(name)
            own = list(keeper.line_ids.sorted(key=lambda line: (line.sequence, line.id)))
            # A date bound already living on the edit script stays a search
            # bound. Marking it on the card is how the list loses its range.
            card = []
            for line in own:
                if (line.field_name or '') in (FROM, TO):
                    bounds |= line
                else:
                    card.append(line)
            keys = [line for line in card if line.field_name == 'sequence_code']
            rest = [line for line in card if line.field_name != 'sequence_code']
            for index, line in enumerate(keys + rest, 1):
                line.write({
                    'sequence': index,
                    'on_record': True,
                    'is_key': line.field_name == 'sequence_code',
                    'in_search': line.field_name in search_names,
                })
            start = len(keys) + len(rest)
            for offset, line in enumerate(
                bounds.sorted(key=lambda line: (line.sequence, line.id)),
            ):
                line.write({
                    'template_id': keeper.id,
                    'sequence': start + offset + 1,
                    'in_search': True,
                    'on_record': False,
                    'is_key': False,
                })
            bare = kind.with_context(lang=False)
            spoken = search_heads.get(kind.key) or (
                'Filter %s' % (bare.name or kind.key),
                '',
            )
            keeper.with_context(lang=False).write({
                'key': kind.key,
                'heading_create': (add.with_context(lang=False).heading if add else '') or '',
                'heading_edit': (edit.with_context(lang=False).heading if edit else '') or '',
                'heading_search': spoken[0],
                'done_create': (add.with_context(lang=False).done_line if add else '') or '',
                'done_edit': (edit.with_context(lang=False).done_line if edit else '') or '',
            })
            es = {}
            if add:
                es['heading_create'] = add.with_context(lang='es_ES').heading or ''
                es['done_create'] = add.with_context(lang='es_ES').done_line or ''
            if edit:
                es['heading_edit'] = edit.with_context(lang='es_ES').heading or ''
                es['done_edit'] = edit.with_context(lang='es_ES').done_line or ''
            es['heading_search'] = spoken[1] or spoken[0]
            keeper.with_context(lang='es_ES').write(es)
            drop = tpls - keeper
            leftovers = drop.mapped('line_ids').filtered(
                lambda line: line.template_id.id != keeper.id
            )
            if leftovers:
                leftovers.unlink()
            if drop:
                drop.unlink()
            folded += 1
        if folded:
            _logger.info('Secretary: folded %s kind script(s) into one', folded)

    @api.model
    def listing_from_parts(self, select, table):
        """Filter lines plus table lines, as the phone already consumes a list."""
        from ..utils.list_script import EVERYONE, FROM, TO

        if not select or not table:
            return {}
        columns = table.columns()
        if not columns:
            return {}
        from_line = to_line = everyone_line = None
        extra_lines = []
        for line in select.line_ids:
            name = line.field_name or ''
            if name == FROM:
                from_line = line
            elif name == TO:
                to_line = line
            elif name == EVERYONE:
                everyone_line = line
            elif name:
                extra_lines.append(line)
        if not from_line or not to_line:
            return {}
        when = (from_line.reads or to_line.reads or '').strip()
        if not when:
            return {}
        who_line = None
        if everyone_line and extra_lines:
            who_line = extra_lines.pop(0)
        model_name = ''
        if select.kind_id:
            model_name = select.kind_id.model_name or ''
        Model = None
        if model_name and model_name in self.env:
            Model = self.env[model_name]
        extra = []
        for line in extra_lines:
            name = line.field_name
            field = Model._fields.get(name) if Model is not None else None
            if Model is not None and name not in Model._fields:
                continue
            extra.append({
                'field': name,
                'label': line.label or name,
                'also': split_words(line.aka),
                'type': field.type if field is not None else 'char',
                'relation': (
                    getattr(field, 'comodel_name', None) or ''
                    if field is not None else ''
                ),
                'reads': line.reads or '',
                'domain': line.rows_domain() if hasattr(line, 'rows_domain') else [],
                'many': False,
            })
        out = {
            'button': table.heading or '',
            'ask': select.heading or '',
            'when': when,
            'from_label': from_line.label or '',
            'to_label': to_line.label or '',
            'from_also': split_words(from_line.aka),
            'to_also': split_words(to_line.aka),
            'everyone': split_words(everyone_line.aka if everyone_line else ''),
            'filters': extra,
            'columns': columns,
        }
        if who_line:
            out['who'] = who_line.field_name
            out['who_label'] = who_line.label or ''
            out['who_also'] = split_words(who_line.aka)
        return out

    def listing(self):
        """How this list opens and what it shows. Empty when it cannot.

        Leftover one-row lists (job=list) still answer here. The seed
        now splits filter and table; the kind joins those two.
        """
        if len(self) != 1:
            return {}
        columns = self.columns()
        if self.job != JOB_LIST or not self.who_field or not self.when_field:
            return {}
        if not columns:
            return {}
        return {
            'button': self.button or '',
            'ask': self.heading or '',
            'who': self.who_field,
            'when': self.when_field,
            'who_label': self.who_label or '',
            'who_also': split_words(self.who_aka),
            'from_label': self.from_label or '',
            'to_label': self.to_label or '',
            'from_also': split_words(self.from_aka),
            'to_also': split_words(self.to_aka),
            'everyone': split_words(self.everyone_aka),
            'columns': columns,
        }

    def action_reseed(self):
        """Throw this script away and take the module's again, on purpose.

        The only thing that overwrites a script somebody edited. Asked for
        by a person looking at it, never by a restart going past.
        """
        self.ensure_one()
        ensure_ai_admin(self.env)
        self.reload_from_seed(keys={self.key})
        return {'type': 'ir.actions.client', 'tag': 'reload'}

    @api.model
    def reload_from_seed(self, keys=None, replace_existing=True):
        """This module's file, then whatever another module adds after.

        The file here may be missing. That is an empty pass, not a
        failure: the kinds can live in the module that owns the record.
        """
        ensure_ai_admin(self.env)
        rename_factory_list_keys(self.env)
        return self._reload_seed_file(
            None, keys=keys, replace_existing=replace_existing,
        )

    @api.model
    def _reload_seed_file(self, path, keys=None, replace_existing=True):
        """Put one data file back on the form, matching each script by key.

        The XML is the English seed. Writing it onto a new row id throws
        the catalogs away, so a Spanish form went back to Name. The same
        xmlid is written in place; leftover lines that are not in the
        file are unlinked; then the catalogs are applied again.
        """
        from ..utils.script_seed import fingerprint, lines_of, read_seed

        if keys is not None:
            keys = {RENAMED_KEYS.get(key, key) for key in keys}
        data = read_seed(path)
        wanted = [
            spec for spec in data['templates']
            if keys is None or spec['key'] in keys
        ]
        Kind = self.env['secretary.draft.kind'].sudo()
        Line = self.env['secretary.script.template.line'].sudo()
        stats = {'created': 0, 'updated': 0, 'skipped': 0}
        if keys is None:
            for spec in data['kinds']:
                self._put_seed_kind(Kind, spec)
        for spec in wanted:
            kind = Kind.search([('key', '=', spec['kind_key'])], limit=1)
            if not kind:
                stats['skipped'] += 1
                continue
            lines = lines_of(data, spec['key'])
            stamp = fingerprint(spec, lines)
            vals = self._seed_template_values(spec, kind, stamp)
            row = self.sudo().search([('key', '=', spec['key'])], limit=1)
            if row and not replace_existing:
                stats['skipped'] += 1
                continue
            if row:
                self._write_source(row, vals)
                stats['updated'] += 1
            else:
                row = self.sudo().with_context(lang=False).create(
                    dict(vals, key=spec['key']),
                )
                stats['created'] += 1
            self._put_xmlid(spec['xmlid'], row)
            keep_ids = set()
            for line in lines:
                rec = self._put_seed_line(Line, row, line)
                keep_ids.add(rec.id)
            leftovers = row.line_ids.filtered(
                lambda line: line.id not in keep_ids
            )
            if leftovers:
                leftovers.unlink()
        if keys is None:
            self.drop_gone_templates()
        self._apply_catalog_to_seed()
        self.take_published_lines(replace_existing=True)
        return stats

    def _seed_template_values(self, spec, kind, stamp):
        values = dict(spec.get('values') or {})
        values.pop('key', None)
        values.update({
            'kind_id': kind.id,
            'seeded': True,
            'seed_print': stamp,
            'seed_print_now': False,
        })
        if 'sequence' in values:
            values['sequence'] = int(values['sequence'] or 10)
        return values

    def _seed_line_values(self, spec):
        values = dict(spec.get('values') or {})
        if 'sequence' in values:
            values['sequence'] = int(values['sequence'] or 10)
        return values

    def _put_seed_kind(self, Kind, spec):
        values = dict(spec.get('values') or {})
        key = values.pop('key', spec.get('key'))
        if 'sequence' in values:
            values['sequence'] = int(values['sequence'] or 10)
        row = Kind.search([('key', '=', key)], limit=1)
        if not row:
            row = Kind.with_context(lang=False).create(dict(values, key=key))
        else:
            self._write_source(row, values)
        self._put_xmlid(spec['xmlid'], row)

    def _put_xmlid(self, xmlid, record):
        """So the next ``-u`` finds this row and leaves it alone."""
        if not xmlid or not record:
            return
        Data = self.env['ir.model.data'].sudo()
        module = self.env.context.get('secretary_seed_module') or 'pns_secretary'
        found = Data.search([
            ('module', '=', module), ('name', '=', xmlid),
        ], limit=1)
        payload = {
            'model': record._name,
            'res_id': record.id,
            'noupdate': True,
        }
        if found:
            found.write(payload)
            return
        Data.create(dict(payload, module=module, name=xmlid))

    def _record_of_xmlid(self, xmlid, Model):
        """The row this xmlid already points at, or an empty recordset."""
        if not xmlid:
            return Model.browse()
        found = self.env['ir.model.data'].sudo().search([
            ('module', '=', self.env.context.get('secretary_seed_module') or 'pns_secretary'),
            ('name', '=', xmlid),
            ('model', '=', Model._name),
        ], limit=1)
        if not found or not found.res_id:
            return Model.browse()
        return Model.browse(found.res_id).exists()

    def _write_source(self, record, values):
        """Write English. Do not stamp the current UI language over it."""
        record.with_context(lang=False).write(values)

    def _put_seed_line(self, Line, row, line):
        """Same xmlid, same row id, so the catalogs still have a target."""
        xmlid = line.get('xmlid')
        values = dict(self._seed_line_values(line), template_id=row.id)
        rec = self._record_of_xmlid(xmlid, Line)
        if not rec:
            field = values.get('field_name')
            if field:
                rec = row.line_ids.filtered(
                    lambda item: item.field_name == field and not item.provider
                )[:1]
        if rec:
            self._write_source(rec, values)
        else:
            rec = Line.with_context(lang=False).create(values)
        self._put_xmlid(xmlid, rec)
        return rec

    def _active_langs(self):
        return [
            code for code in self.env['res.lang'].sudo().search([
                ('active', '=', True),
            ]).mapped('code')
            if code
        ]

    def _catalog_word(self, english, lang):
        """The catalog for this source in ``lang``, or empty.

        Odoo 14 has no ``env._``. ``_()`` there reads the request
        language, not ``with_context``. After Restore the form is the
        capture only if this finds the word and writes it on the row.
        """
        if not english or not lang:
            return ''
        modules = ['pns_secretary', 'pns_partner_ext']
        extra = self.env.context.get('secretary_seed_module')
        if extra and extra not in modules:
            modules.append(extra)
        Trans = self.env.get('ir.translation')
        if Trans is not None:
            found = Trans.sudo().search([
                ('src', '=', english),
                ('lang', '=', lang),
                ('module', 'in', modules),
                ('value', '!=', False),
                ('value', '!=', ''),
            ], limit=1)
            if found and found.value and found.value != english:
                return found.value
        gettext = getattr(self.env, '_', None)
        if callable(gettext):
            try:
                word = self.env(context=dict(self.env.context, lang=lang))._(
                    english,
                )
            except Exception:
                word = ''
            if word and word != english:
                return word
        if (self.env.context or {}).get('lang') == lang:
            word = _(english)
            if word and word != english:
                return word
        return ''

    def _apply_catalog_to_seed(self):
        """The file is English. The catalogs say the other languages.

        Restore used to mint new ids, so Nombre pointed at a row that
        no longer existed. Writing in place keeps the id; this is the
        same load Language → Reload already does, scoped to this module
        and to the modules that publish a column.
        """
        langs = self._active_langs()
        if not langs:
            return
        modules = ['pns_secretary']
        extra = self.env.context.get('secretary_seed_module')
        if extra and extra not in modules:
            modules.append(extra)
        Module = self.env.get('ir.module.module')
        if Module is not None:
            extra = Module.sudo().search([
                ('name', '=', 'pns_partner_ext'),
                ('state', '=', 'installed'),
            ])
            modules.extend(extra.mapped('name'))
        Trans = self.env.get('ir.translation')
        load = getattr(Trans, '_load_module_terms', None) if Trans is not None else None
        try:
            with self.env.cr.savepoint():
                if load:
                    try:
                        load(modules, langs, overwrite=True)
                    except TypeError:
                        load(modules, langs)
                self._paint_seed_langs(langs)
        except Exception:
            _logger.warning(
                'Secretary: catalogs were not applied after restore',
                exc_info=True,
            )

    def _paint_seed_langs(self, langs):
        """Write the catalog onto seeded rows so the form is not leftover English."""
        self._paint_recordset_langs(
            self.env['secretary.draft.kind'].sudo().search([]), langs,
        )
        self._paint_recordset_langs(
            self.sudo().search([('seeded', '=', True)]), langs,
        )
        self._paint_recordset_langs(
            self.env['secretary.script.template.line'].sudo().search([
                ('template_id.seeded', '=', True),
                ('provider', '=', False),
            ]),
            langs,
        )
        Trans = self.env.get('ir.translation')
        if Trans is not None and hasattr(Trans, 'clear_caches'):
            Trans.clear_caches()

    def _paint_recordset_langs(self, records, langs):
        # One model at a time: Odoo will not union kinds with templates.
        for record in records:
            src = record.with_context(lang=False)
            values = {}
            for name, field in record._fields.items():
                if not getattr(field, 'translate', False):
                    continue
                raw = src[name]
                if isinstance(raw, str) and raw:
                    values[name] = raw
            if not values:
                continue
            for lang in langs:
                if not lang or lang == 'en_US' or lang.startswith('en_'):
                    continue
                painted = {}
                for name, english in values.items():
                    word = self._catalog_word(english, lang)
                    if word:
                        painted[name] = word
                if painted:
                    record.with_context(lang=lang).write(painted)

    def _paint_published_langs(self):
        """Hook labels use the owner's catalog, not this module's."""
        langs = [
            lang for lang in self._active_langs()
            if lang and lang != 'en_US' and not lang.startswith('en_')
        ]
        if not langs:
            return
        Line = self.env['secretary.script.template.line'].sudo()
        for model_name in sorted(self.env.registry.models):
            Model = self.env.get(model_name)
            if Model is None:
                continue
            for lang in langs:
                local = Model.with_context(lang=lang)
                for offered in self._hook_answers(local, SCRIPT_LINES_HOOK):
                    for spec in offered:
                        if not isinstance(spec, dict) or not spec.get('field'):
                            continue
                        rows = Line.search([
                            ('field_name', '=', spec['field']),
                            ('template_id.kind_id.model_name', '=', spec.get('model') or model_name),
                            ('provider', '!=', False),
                        ])
                        if not rows:
                            continue
                        src_row = rows.with_context(lang=False)[:1]
                        vals = {}
                        label = spec.get('label') or ''
                        aka = join_words(spec.get('aka'))
                        if label and label != (src_row.label or ''):
                            vals['label'] = label
                        if aka and aka != (src_row.aka or ''):
                            vals['aka'] = aka
                        if vals:
                            rows.with_context(lang=lang).write(vals)

    def action_open_field_picker(self):
        """Pick the fields off a view instead of typing column names in."""
        self.ensure_one()
        picker = self.env['secretary.script.picker'].create({
            'template_id': self.id,
        })
        return {
            'type': 'ir.actions.act_window',
            'name': _('Take fields from a view'),
            'res_model': 'secretary.script.picker',
            'res_id': picker.id,
            'view_mode': 'form',
            'target': 'new',
        }

    # ── Lines other modules put here ─────────────────────────────────────

    @api.model
    def take_published_lines(self, replace_existing=False):
        """Walk leftover hooks without letting them invent FAB questions.

        The plantilla is the source of what the phone asks. A hook used
        to create a line on install and unlink it on uninstall, so a
        field appeared or vanished with nobody looking at the script.
        That path is closed: a spec for a field the script does not
        already have is ignored, and a published copy of a seed line
        is dropped so the phone asks it once.

        ``replace_existing`` is kept so Restore can call this the same
        way it always did. It does not put a hook in charge of a row.
        """
        ensure_ai_admin(self.env)
        wanted = {}
        for model_name in sorted(self.env.registry.models):
            Model = self.env.get(model_name)
            if Model is None:
                continue
            english = Model.with_context(lang='en_US')
            for offered in self._hook_answers(english, SCRIPT_LINES_HOOK):
                for spec in offered:
                    if not isinstance(spec, dict) or not spec.get('field'):
                        continue
                    wanted.setdefault(model_name, []).append(spec)
        Line = self.env['secretary.script.template.line'].sudo()
        for provider, specs in wanted.items():
            for spec in specs:
                self._take_one_line(
                    Line, provider, spec, replace=replace_existing,
                )
        self._one_field_one_line()
        self._paint_published_langs()
        return True

    def _one_field_one_line(self):
        """The phone asks each column once. Seed wins over a published copy."""
        extras = self.env['secretary.script.template.line'].browse()
        for template in self.search([]):
            seen = set()
            rows = template.line_ids.sorted(
                lambda line: (1 if line.provider else 0, line.id),
            )
            for line in rows:
                name = line.field_name
                if not name:
                    continue
                if name in seen:
                    extras |= line
                else:
                    seen.add(name)
        if extras:
            extras.unlink()

    def _hook_answers(self, Model, name):
        """Every inherit that wrote this method, not only the last one."""
        seen = set()
        out = []
        for cls in type(Model).mro():
            raw = cls.__dict__.get(name)
            if raw is None or not callable(raw):
                continue
            key = id(getattr(raw, '__func__', raw))
            if key in seen:
                continue
            seen.add(key)
            try:
                offered = raw(Model) or []
            except Exception:
                _logger.warning(
                    'Secretary: %s.%s could not say what it adds to a script',
                    Model._name, name, exc_info=True,
                )
                continue
            if offered:
                out.append(offered)
        return out

    def _take_one_line(self, Line, provider, spec, replace=False):
        """Match a leftover published spec to a line the plantilla already has.

        Nothing is created. Nothing is overwritten. ``Line``, ``provider``
        and ``replace`` stay on the signature because Restore still calls
        this the old way; they do not open a door back to magic fields.
        """
        _unused = (Line, provider, replace)
        model = spec.get('model')
        jobs = tuple(spec.get('jobs') or (JOB_ADD,))
        if not model:
            return set()
        scripts = self.search([
            ('kind_id.model_name', '=', model), ('job', 'in', list(jobs)),
        ])
        out = set()
        for script in scripts:
            found = script.line_ids.filtered(
                lambda line: line.field_name == spec['field']
            )[:1]
            if found:
                out.add(found.id)
        return out

    @api.model
    def print_of(self, published):
        """A short stamp of what the owner published, to spot a real change."""
        raw = json.dumps(published, sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(raw.encode('utf-8')).hexdigest()[:32]

    # ── Backup ───────────────────────────────────────────────────────────

    def to_backup(self):
        """This script as records, kind included so it can be found again.

        The file is the source of the rows. Not the form title, not the
        column labels, not the help under the grid. Blank text stays out.
        False stays: an inactive script is not an empty box.
        """
        from ..utils.script_backup import backup_langs, compact

        self.ensure_one()
        src = self.with_context(lang=False)
        lines = []
        # The number is the place in the order the phone already shows
        # (sequence, then the row). A repeated number is not an order.
        for index, line in enumerate(src.line_ids, start=1):
            one = compact({
                'sequence': index,
                'field_name': line.field_name,
                'label': line.label or '',
                'aka': line.aka or '',
                'default_value': line.default_value or '',
                'required': line.required,
                'role': line.role,
                'domain': line.domain or '',
                'reads': line.reads or '',
                'is_link': line.is_link,
                'provider': line.provider or '',
                'propose_from': line.propose_from or '',
                'guide_context': line.guide_context or '',
            })
            spoken = backup_langs(line)
            if spoken:
                one['langs'] = spoken
            lines.append(one)
        out = compact({
            'key': src.key,
            'kind_key': src.kind_id.key,
            'job': src.job,
            'heading': src.heading or '',
            'done_line': src.done_line or '',
            'button': src.button or '',
            'who_field': src.who_field or '',
            'who_label': src.who_label or '',
            'who_aka': src.who_aka or '',
            'when_field': src.when_field or '',
            'from_label': src.from_label or '',
            'to_label': src.to_label or '',
            'from_aka': src.from_aka or '',
            'to_aka': src.to_aka or '',
            'everyone_aka': src.everyone_aka or '',
            'sequence': src.sequence,
            'active': src.active,
            'seeded': src.seeded,
            'seed_print': src.seed_print or '',
            'lines': lines,
        })
        spoken = backup_langs(self)
        if spoken:
            out['langs'] = spoken
        return out

    @api.model
    def backup_payload(self, records=None):
        """Every script, or the ones given, as one JSON-able document.

        ``what`` names the artifact, same idea as an IA bundle. No clock,
        no database name, no version the import does not read.
        """
        from ..utils.script_backup import compact

        rows = records if records is not None else self.search([
            '|', ('active', '=', True), ('active', '=', False),
        ])
        Kind = self.env['secretary.draft.kind'].sudo()
        kinds = Kind.search([
            '|', ('active', '=', True), ('active', '=', False),
        ])
        return compact({
            'what': 'secretary.script.template',
            'kinds': [kind.to_backup() for kind in kinds],
            'scripts': [row.to_backup() for row in rows],
        })

    @api.model
    def restore_backup(self, payload, replace_existing=True):
        """Put a backup back. Counts and reasons, never a traceback.

        One bad line does not throw the rest of the file away. A field this
        model has never heard of is left out and said. A kind the file
        names is created if it is missing, so export → wipe → import
        brings the work back.
        """
        ensure_ai_admin(self.env)
        from ..utils.script_backup import (
            kinds_from_payload,
            scripts_from_payload,
            unheard,
        )

        stats = {
            'created': 0, 'updated': 0, 'skipped': 0,
            'errors': [], 'warnings': [],
        }
        strange, broken = unheard(payload)
        for (section, field), times in sorted(strange.items()):
            stats['warnings'].append(_(
                '%(section)s: the field «%(field)s» is not known here, it was left out (%(times)s).'
            ) % {'section': section, 'field': field, 'times': times})
        for section, times in sorted(broken.items()):
            stats['warnings'].append(_(
                '%(section)s: %(times)s without what a row needs to exist, left out.'
            ) % {'section': section, 'times': times})
        incoming = self.with_context(lang=False, secretary_import=True)
        for row in kinds_from_payload(payload):
            incoming._put_kind(row, replace_existing, stats)
        for row in scripts_from_payload(payload):
            incoming._put_script(row, replace_existing, stats)
        rename_factory_list_keys(self.env)
        return stats

    def _put_kind(self, row, replace_existing, stats):
        """One kind, or nothing. A failure here does not stop the scripts."""
        from ..utils.script_backup import kind_values, spoken_map

        Kind = self.env['secretary.draft.kind'].sudo().with_context(
            lang=False, secretary_import=True,
        )
        values = kind_values(row)
        if not values:
            return Kind.browse()
        for name in ('values_json', 'open_json'):
            raw = values.get(name)
            if isinstance(raw, (dict, list)):
                values[name] = json.dumps(raw)
        key = values.get('key')
        found = Kind.search([('key', '=', key)], limit=1)
        try:
            with self.env.cr.savepoint():
                if found:
                    if replace_existing:
                        found.write({
                            name: values[name]
                            for name in values
                            if name != 'key'
                        })
                    rec = found
                else:
                    rec = Kind.create(values)
        except Exception as err:
            stats['errors'].append('%s: %s' % (key, err))
            return found
        if rec and (not found or replace_existing):
            self._put_langs(rec, spoken_map(row), stats, key)
        return rec

    def _kind_for_script(self, head, replace_existing, stats):
        """The kind this script names, created from the file when missing."""
        from ..utils.script_backup import kind_values

        Kind = self.env['secretary.draft.kind'].sudo()
        key = head.get('kind_key') or ''
        found = Kind.search([('key', '=', key)], limit=1) if key else Kind.browse()
        if found:
            return found
        stub = kind_values({
            'key': key,
            'name': key,
            'model_name': head.get('model_name') or '',
        })
        if not stub:
            return Kind.browse()
        return self._put_kind(stub, replace_existing, stats) or Kind.browse()

    def _put_script(self, row, replace_existing, stats):
        """One script and as many of its lines as will go in."""
        from ..utils.script_backup import lines_of, script_head, spoken_map

        head = script_head(row)
        if not head:
            stats['skipped'] += 1
            stats['errors'].append(_(
                '%(key)s: no job.'
            ) % {'key': (row.get('key') if isinstance(row, dict) else None) or '?'})
            return
        kind = self._kind_for_script(head, replace_existing, stats)
        if not kind:
            stats['skipped'] += 1
            stats['errors'].append(_(
                '%(key)s: nothing here creates «%(kind)s».'
            ) % {'key': head['key'], 'kind': head.get('kind_key') or '?'})
            return
        found = self.search([('key', '=', head['key'])], limit=1)
        if found and not replace_existing:
            stats['skipped'] += 1
            return
        values = {
            name: head[name]
            for name in head
            if name not in ('key', 'kind_key', 'model_name')
        }
        values['kind_id'] = kind.id
        values['seed_print_now'] = False
        try:
            with self.env.cr.savepoint():
                if found:
                    found.with_context(
                        lang=False, secretary_import=True,
                    ).write(values)
                    stats['updated'] += 1
                    rec = found
                else:
                    rec = self.with_context(
                        lang=False, secretary_import=True,
                    ).create(dict(values, key=head['key']))
                    stats['created'] += 1
        except Exception as err:
            stats['skipped'] += 1
            stats['errors'].append('%s: %s' % (head['key'], err))
            return
        self._put_langs(rec, spoken_map(row), stats, head['key'])
        self._put_lines(rec, lines_of(row), stats, head['key'])

    def _put_langs(self, record, langs, stats, key):
        """Write every language the file brought, on this same row.

        A language this instance does not have is said and skipped. The
        English source is already written. An old file with no ``langs``
        leaves whatever translation the row already has.
        """
        if not record or not langs:
            return
        installed = set(self._active_langs())
        names = {
            name for name, field in record._fields.items()
            if getattr(field, 'translate', False)
        }
        for code, values in langs.items():
            if code not in installed:
                stats['errors'].append('%s: %s is not installed' % (key, code))
                continue
            for name in sorted(set(values) - names):
                stats['warnings'].append(_(
                    '%(section)s: the field «%(field)s» is not known here, it was left out (%(times)s).'
                ) % {'section': key, 'field': '%s, %s' % (name, code), 'times': 1})
            painted = {
                name: text for name, text in values.items()
                if name in names
            }
            if not painted:
                continue
            try:
                with self.env.cr.savepoint():
                    record.with_context(
                        lang=code, secretary_import=True,
                    ).write(painted)
            except Exception as err:
                stats['errors'].append('%s (%s): %s' % (key, code, err))

    def _put_lines(self, template, lines, stats, key):
        """Each line on its own. One that fails stays out; the others stay.

        The same field keeps the same row. Deleting it and creating another
        threw away the id the catalogs and the previous translation pointed
        at, so a round trip came back in English only.
        """
        Line = self.env['secretary.script.template.line'].sudo().with_context(
            lang=False, secretary_import=True,
        )
        by_field = {}
        for line in template.line_ids:
            by_field.setdefault(line.field_name, line)
        seen = set()
        for values in lines:
            spoken = values.pop('langs', None)
            field = values.get('field_name')
            seen.add(field)
            try:
                with self.env.cr.savepoint():
                    found = by_field.get(field)
                    if found:
                        self._write_source(found, values)
                        rec = found
                    else:
                        rec = Line.create(dict(values, template_id=template.id))
                        by_field[field] = rec
            except Exception as err:
                stats['errors'].append('%s.%s: %s' % (key, field, err))
                continue
            self._put_langs(rec, spoken, stats, '%s.%s' % (key, field))
        gone = template.line_ids.filtered(
            lambda line: line.field_name not in seen
        )
        if gone:
            try:
                with self.env.cr.savepoint():
                    gone.unlink()
            except Exception as err:
                stats['errors'].append('%s: %s' % (key, err))


class SecretaryScriptTemplateLine(models.Model):
    _name = 'secretary.script.template.line'
    _description = 'Secretary script field'
    _order = 'sequence, id'

    def _valid_field_parameter(self, field, name):
        # Odoo 19 reads sortable=. Odoo 14 prints a warning and ignores it.
        return name == 'sortable' or super()._valid_field_parameter(field, name)

    def init(self):
        """Fold the four jobs once the new columns on this table exist.

        Doing it from the template's ``init`` writes ``is_key`` before this
        table has the column, the upgrade rolls the data back, and the
        eight old scripts stay.

        On a fresh install the kinds' table may not exist yet, and there
        is nothing old to fold.
        """
        super().init()
        self.env.cr.execute(
            "SELECT 1 FROM information_schema.tables WHERE table_name = %s",
            (self.env['secretary.draft.kind']._table,),
        )
        if self.env.cr.fetchone():
            self.env['secretary.script.template'].fold_kind_scripts()
        """The lines a hook built give way to the ones the module ships.

        The scripts used to be assembled by asking every model, so their
        lines were made in code and carry no external id. The data file
        has ids of its own, matches nothing, and lays a second set of
        lines on top of the first — which is exactly what happened: every
        field twice on the card.

        Adopting them one by one would mean a table of twenty-four names
        kept in step with the file by hand. So they go instead, once, and
        the file writes them again: the words are the module's anyway.

        Only the six that moved, and only while they still carry a
        fingerprint. Another module's hook still builds its own scripts
        the old way and must not lose them, and once the fingerprint is
        cleared a line added here by hand is safe for good.
        """
        super().init()
        cr = self.env.cr
        cr.execute(
            "SELECT 1 FROM information_schema.columns "
            "WHERE table_name = 'secretary_script_template' "
            "AND column_name = 'seed_print'"
        )
        if not cr.fetchone():
            return True
        cr.execute(
            "SELECT id FROM secretary_script_template "
            "WHERE key IN %s AND seed_print IS NOT NULL AND seed_print <> ''",
            (tuple(ADOPTED.values()),),
        )
        built = tuple(row[0] for row in cr.fetchall())
        if not built:
            return True
        cr.execute(
            "DELETE FROM secretary_script_template_line "
            "WHERE template_id IN %s", (built,)
        )
        # The fingerprint goes with them, so this never runs twice.
        cr.execute(
            "UPDATE secretary_script_template SET seed_print = NULL "
            "WHERE id IN %s", (built,)
        )
        _logger.info(
            'Secretary: %s script(s) handed over from the hook to the seed',
            len(built),
        )
        return True

    template_id = fields.Many2one(
        'secretary.script.template', required=True, ondelete='cascade',
    )
    sequence = fields.Integer(default=10, sortable=False)
    field_name = fields.Char(
        string='Field', required=True, sortable=False,
        help='The technical column on the record.',
    )
    label = fields.Char(
        string='Called', translate=True, sortable=False,
        help='What it is called on the script. The name is also what gets '
             'said in front of the value, so one word beats four. Empty = '
             'whatever the model calls it.',
    )
    aka = fields.Char(
        string='Other words', translate=True, sortable=False,
        help='The other words it goes by out loud, separated by |. A field '
             'known by one word only is a field that never gets filled in.',
    )
    default_value = fields.Char(
        string='Default value', translate=True, sortable=False,
        help='What the card already says before anybody talks. Plain text, '
             'or one of the brace codes listed on this form.',
    )
    required = fields.Boolean(
        sortable=False,
        help='The card is not done until this has been said. Off, it is '
             'offered and never owed: filled in when it comes up.',
    )
    role = fields.Selection(
        [('ask', 'Asked'), ('column', 'Shown on the list')],
        string='Role',
        default='ask', required=True, sortable=False,
    )
    domain = fields.Char(
        string='Which rows', sortable=False,
        help='Which rows of the other model are on this list. A table can '
             'hold both the business areas and the sales teams Odoo ships '
             'with, and the second lot are not an answer to this.',
    )
    provider = fields.Char(
        readonly=True, sortable=False,
        help='The module that published this line. Blank means it was made '
             'here. Only what a module published is taken back when that '
             'module stops publishing it.',
    )
    reads = fields.Char(
        string='Read in', sortable=False,
        help='The column people actually read, when the name is not it. '
             'Eleven rows all saying «Sales» are no list at all.',
    )
    is_link = fields.Boolean(
        string='Is the record', sortable=False,
        help='List columns only: this cell is what opens the record and '
             'what a tap marks.',
    )
    is_key = fields.Boolean(
        string='Key', sortable=False,
        help='The record already has it, so creating one does not ask. '
             'It is still on the card and on the table.',
    )
    in_search = fields.Boolean(
        string='Search', sortable=False,
        help='The list filter asks this. A date bound is only this: '
             'it is not a column of the record.',
    )
    on_record = fields.Boolean(
        string='On the card', default=True, sortable=False,
        help='Shown when creating, changing, and in the table. Off, the '
             'line is only a search bound.',
    )
    listable = fields.Boolean(
        string='Pick list', sortable=False,
        help='The loupe on this line opens the values it can take.',
    )
    propose_from = fields.Char(
        string='Propose from', sortable=False,
        help='Technical column of another line, such as partner_id. Left '
             'unsaid, this line is proposed from what was dictated and from '
             'the last records with the same value there. In doubt, the list '
             'comes out. Empty = never proposed.',
    )
    guide_context = fields.Char(
        string='Explained by', sortable=False,
        help='Code of the AI context that says what goes in each value of '
             'this line. The AI reads it before proposing one.',
    )

    @api.constrains('domain')
    def _check_the_domain_can_be_read(self):
        """Typed wrong, it used to filter nothing and say nothing.

        The card then offered the whole table, which looks like the filter
        working badly rather than not running at all, and there is nowhere
        to see which of the two it was.
        """
        if self.env.context.get('secretary_import'):
            return
        for line in self:
            text = (line.domain or '').strip()
            if text and not read_domain(text):
                raise ValidationError(_(
                    '«%s» is not a domain. Write it as Odoo does, '
                    '[("field", "=", value)], or as JSON.'
                ) % text)

    def words(self):
        self.ensure_one()
        return split_words(self.aka)

    def rows_domain(self):
        """Which rows are on this field's list.

        Read the two ways a domain gets written here. Odoo's own expression
        builder hands out ``[("parent_id", "=", False)]``, which is Python
        and not JSON; a backup file carries JSON. Both are the same domain
        and refusing one of them only teaches people that the field lies.

        Nonsense reads as no domain: better the whole table than a card
        nobody can finish. Getting it in is what the form refuses.
        """
        self.ensure_one()
        return read_domain(self.domain)
