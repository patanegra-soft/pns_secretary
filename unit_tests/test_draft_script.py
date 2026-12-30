# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""A record dictated against a script, and what never happens while it is."""
import importlib.util
import sys
import types
from pathlib import Path

from _pack import engine_file, pack_files, pack_seed, pack_text

_ROOT = Path(__file__).resolve().parents[1]
_APP = _ROOT / 'common' / 'static' / 'src' / 'app'
_JS = (_APP / 'js' / 'app.js').read_text(encoding='utf-8')
_CSS = (_APP / 'css' / 'app.css').read_text(encoding='utf-8')
_CTRL = (
    _ROOT / 'common' / 'controllers' / 'secretary.py'
).read_text(encoding='utf-8')
_KIND = (
    _ROOT / 'common' / 'models' / 'secretary_draft_kind.py'
).read_text(encoding='utf-8')
_PACK_LEAD = pack_text('common/models/crm_lead.py')


def _load(name, path, package=None):
    """Import one file without dragging Odoo in behind it."""
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def _draft_script():
    """``draft_script`` with the engine stubbed out."""
    pkg = types.ModuleType('odoo')
    addons = types.ModuleType('odoo.addons')
    mcp = types.ModuleType('odoo.addons.pns_ai_mcp')
    utils = types.ModuleType('odoo.addons.pns_ai_mcp.utils')
    required = types.ModuleType('odoo.addons.pns_ai_mcp.utils.required_fields')
    required.FROM_FORM = 'form'
    required.FROM_MODEL = 'model'
    required.FROM_AGENT = 'agent'
    required.fields_wanted = lambda env, model, values=None: []
    required._label_of = lambda Model, name: name
    utils.required_fields = required
    mcp.utils = utils
    addons.pns_ai_mcp = mcp
    pkg.addons = addons
    # The words in braces a line can start on live on this side.
    secretary = types.ModuleType('odoo.addons.pns_secretary')
    sec_utils = types.ModuleType('odoo.addons.pns_secretary.utils')
    marks = _load(
        'placeholders', _ROOT / 'common' / 'utils' / 'placeholders.py',
    )
    lists = _load(
        'list_script', _ROOT / 'common' / 'utils' / 'list_script.py',
    )
    named = _load(
        'named_row', _ROOT / 'common' / 'utils' / 'named_row.py',
    )
    sec_utils.named_row = named
    sec_utils.placeholders = marks
    sec_utils.list_script = lists
    secretary.utils = sec_utils
    addons.pns_secretary = secretary
    for name, mod in (
        ('odoo', pkg), ('odoo.addons', addons),
        ('odoo.addons.pns_ai_mcp', mcp),
        ('odoo.addons.pns_ai_mcp.utils', utils),
        ('odoo.addons.pns_ai_mcp.utils.required_fields', required),
        ('odoo.addons.pns_secretary', secretary),
        ('odoo.addons.pns_secretary.utils', sec_utils),
        ('odoo.addons.pns_secretary.utils.placeholders', marks),
        ('odoo.addons.pns_secretary.utils.list_script', lists),
        ('odoo.addons.pns_secretary.utils.named_row', named),
    ):
        sys.modules[name] = mod
    return _load(
        'draft_script', _ROOT / 'common' / 'utils' / 'draft_script.py',
    )


def _affinity(fn):
    """Stand in for the name lookup, which lives on the other side."""
    fake = types.ModuleType('odoo.addons.pns_ai_mcp.utils.name_affinity')
    fake.search_by_affinity = fn
    sys.modules['odoo.addons.pns_ai_mcp.utils.name_affinity'] = fake


class _Line(object):
    """One row of a template, as much of it as the script asks for."""

    def __init__(self, name, label='', aka=(), required=True,
                 domain=(), reads='', default_value='', listable=False,
                 propose_from='', guide_context=''):
        self.field_name = name
        self.label = label
        self.required = required
        self.role = 'ask'
        self.reads = reads
        self.default_value = default_value
        self.listable = bool(listable)
        self.propose_from = propose_from
        self.guide_context = guide_context
        self._aka = list(aka)
        self._domain = list(domain)

    def words(self):
        return list(self._aka)

    def rows_domain(self):
        return list(self._domain)


class _Template(list):
    """A script: its lines, and the two words the card is topped and closed with."""

    def __init__(self, lines=(), heading='', done_line=''):
        super().__init__(lines)
        self.heading = heading
        self.done_line = done_line

    def asked_lines(self):
        return [line for line in self if line.role == 'ask']


class _Kind(object):
    key = 'notice'
    name = 'Aviso'
    model_name = 'crm.lead'

    def __init__(self, add=(), edit=(), open_domain=(), heads=None):
        self._add = _Template(add)
        self._edit = _Template(edit)
        self._open = list(open_domain)
        self._heads = dict(heads or {})

    def fixed_values(self):
        return {'sub_type': 'notice'}

    def headings(self):
        return self._heads

    def script_of(self, record=None):
        return self._edit if record is not None else self._add

    def template_for(self, job):
        if job == 'list-select':
            return getattr(self, '_select', None)
        return self._edit if job == 'edit' else self._add

    def open_domain(self):
        return self._open


def test_a_table_on_a_phone_has_an_end():
    mod = _draft_script()
    from common.utils.row_limits import DEFAULT_CHOICES
    assert DEFAULT_CHOICES == 20


def test_what_the_kind_is_born_with_is_not_asked_for_again():
    """Left on the script, it is a question whose answer is already written."""
    seed = _KIND.split('def _seeded_add')[1].split('\n    def ')[0]
    assert 'if name in fixed or name in seen:' in seed
    assert "for name in said.get('more') or []:" in seed
    assert 'if name in seen or name in fixed:' in seed


def test_the_script_is_the_template_line_by_line():
    """What used to be worked out on the fly is a list somebody can read."""
    mod = _draft_script()
    env = {'crm.lead': _Model(), 'res.partner': _Model()}
    script = mod.script_for(env, _Kind(add=[
        _Line('name', 'Descripción'),
        _Line('parent_id', 'Cliente', required=False),
    ]))
    assert [f['name'] for f in script['fields']] == ['name', 'parent_id']
    assert script['label'] == 'Aviso'
    # Owed or only offered: the line says which, and the card closes on
    # what is owed. The asterisk is this flag, not the Odoo form.
    assert [f['source'] for f in script['fields']] == ['model', 'form']
    assert [f['required'] for f in script['fields']] == [True, False]


def test_a_line_naming_a_column_this_database_lost_is_skipped():
    """A question nobody can answer would hold the card open forever."""
    mod = _draft_script()
    env = {'crm.lead': _Model()}
    script = mod.script_for(env, _Kind(add=[
        _Line('name', 'Descripción'), _Line('gone_field', 'Ghost'),
    ]))
    assert [f['name'] for f in script['fields']] == ['name']


class _Field(object):
    def __init__(self, ftype, store=True, related=None, compute=None,
                 comodel_name=None):
        self.type = ftype
        self.store = store
        self.related = related
        self.compute = compute
        self.comodel_name = comodel_name


class _Model(object):
    _fields = {
        'name': _Field('char'),
        'city': _Field('char'),
        'sequence_code': _Field('char'),
        'create_date': _Field('datetime'),
        'email': _Field('char'),
        'display_name': _Field('char', compute='_compute'),
        'ref_related': _Field('char', related='parent_id.ref'),
        'comment': _Field('text'),
        'parent_id': _Field('many2one'),
        'source_id': _Field('many2one', comodel_name='utm.source'),
        'priority': _Field('selection'),
    }

    def __init__(self, rows=(), selection=None):
        self._rows = list(rows)
        self._selection = selection or []

    def fields_get(self, names):
        return {names[0]: {'selection': self._selection}}

    def search(self, domain, limit=None):
        rows = self._rows[:limit] if limit else self._rows
        return _Rows(_Row(row) for row in rows)


class _Row(object):
    """One record of a recordset, as much as this code asks of one."""

    def __init__(self, values):
        self._values = dict(values)
        self.id = values['id']
        self.display_name = values['name']

    def __getitem__(self, name):
        return self._values.get(name)


class _Rows(list):
    def name_get(self):
        return [(r.id, r.display_name) for r in self]


def test_a_short_list_of_options_is_written_out():
    """Naming one of fourteen is a smaller question than naming it cold."""
    mod = _draft_script()
    teams = [{'id': i, 'name': 'Area %d' % i} for i in range(3)]
    env = {'crm.team': _Model(teams)}
    field = {'name': 'team_id', 'type': 'many2one', 'relation': 'crm.team'}
    assert mod.options_of(env, 'crm.lead', field) == [
        {'id': 0, 'name': 'Area 0'},
        {'id': 1, 'name': 'Area 1'},
        {'id': 2, 'name': 'Area 2'},
    ]


def test_a_long_list_is_not_written_out_at_all():
    mod = _draft_script()
    from common.utils.row_limits import DEFAULT_OPTIONS
    many = [{'id': i, 'name': 'P %d' % i} for i in range(DEFAULT_OPTIONS + 1)]
    env = {'res.partner': _Model(many)}
    field = {'name': 'partner_id', 'type': 'many2one',
             'relation': 'res.partner'}
    assert mod.options_of(env, 'crm.lead', field) == []


def test_a_selection_offers_what_it_reads_as_and_stores_what_it_is():
    mod = _draft_script()
    env = {'crm.lead': _Model(selection=[('a', 'Alta'), ('b', 'Baja')])}
    field = {'name': 'priority', 'type': 'selection', 'relation': ''}
    assert mod.options_of(env, 'crm.lead', field) == [
        {'id': 'a', 'name': 'Alta'}, {'id': 'b', 'name': 'Baja'},
    ]

    script = {'model': 'crm.lead', 'fields': [
        dict(field, label='Priority', source='agent'),
    ]}
    values, labels, choices = mod.resolve(
        env, script, {}, {'priority': 'Alta'},
    )
    assert values['priority'] == 'a'
    assert labels['priority'] == 'Alta'
    assert not choices

    # Not one of its options: it stays owed rather than stored wrong.
    values, _labels, _choices = mod.resolve(
        env, script, {}, {'priority': 'urgentísimo'},
    )
    assert 'priority' not in values


def test_a_field_still_owed_shows_what_can_go_in_it():
    """«Say the business area» is no use without knowing which ones exist."""
    mod = _draft_script()
    areas = [{'id': 3, 'name': 'Lifts'}, {'id': 4, 'name': 'Solar'}]
    script = {'model': 'crm.lead', 'fields': [
        {'name': 'team_id', 'label': 'Area', 'type': 'many2one',
         'relation': 'crm.team', 'source': 'agent', 'choices': areas},
        {'name': 'name', 'label': 'Subject', 'type': 'char',
         'relation': '', 'source': 'model'},
    ]}
    _values, _labels, choices = mod.resolve(
        None, script, {}, {'name': 'Stuck lift'},
    )
    assert [c['field'] for c in choices] == ['team_id']
    assert choices[0]['rows'] == areas

    # Once it is settled it is not asked for again.
    _values, _labels, choices = mod.resolve(
        None, script, {'team_id': 3}, {},
    )
    assert choices == []


def test_a_fields_own_list_is_shown_whole_however_long_it_is():
    """Thirty-three sources are thirty-three, not the twenty of a search.

    Cutting a closed list hides options that exist and nothing on screen
    says so; the limit is for looking customers up, where hundreds fit.
    """
    mod = _draft_script()
    many = [{'id': i, 'name': 'S %d' % i} for i in range(33)]
    script = {'model': 'crm.lead', 'fields': [
        {'name': 'source_id', 'label': 'Origen', 'type': 'many2one',
         'relation': 'utm.source', 'source': 'form', 'choices': many},
    ]}
    _values, _labels, choices = mod.resolve(None, script, {}, {})
    assert len(choices[0]['rows']) == 33
    assert choices[0]['more'] is False


def _areas():
    return [{'id': 1, 'name': '[ILU] Equipos de Iluminación'},
            {'id': 2, 'name': '[EJM] Obras de Ejemplo'}]


def _area_field():
    return {'name': 'team_id', 'label': 'Área de negocio', 'type': 'many2one',
            'relation': 'crm.team', 'source': 'form', 'choices': _areas()}


def test_which_rows_belong_on_a_field_holds_when_the_list_is_too_long():
    """Past forty rows there is no list, and the search is all there is.

    Left off the search, the rule held where it could be checked by eye
    and lapsed exactly where it could not.
    """
    mod = _draft_script()
    asked = []

    def _search(env, model, needles, fields=None, domain=None, limit=None):
        asked.append(domain)
        return [{'id': 3, 'name': 'ACME'}]

    _affinity(_search)
    field = {'name': 'partner_id', 'type': 'many2one',
             'relation': 'res.partner', 'choices': [],
             'rows_from': [['parent_id', '=', False]]}
    rows, _more = mod.candidates_for({'res.partner': _Model()}, field, 'acme')
    assert [row['id'] for row in rows] == [3]
    assert asked == [[['parent_id', '=', False]]]
    # And a field with nothing to narrow still searches the whole table.
    asked.clear()
    mod.candidates_for(
        {'res.partner': _Model()},
        dict(field, rows_from=[]), 'acme',
    )
    assert asked == [None]


def test_the_script_carries_which_rows_so_the_search_can_use_it():
    """The list is dropped when it is too long; what filtered it is not."""
    mod = _draft_script()
    env = {'crm.lead': _Model(), 'res.partner': _Model()}
    script = mod.script_for(env, _Kind(add=[
        _Line('parent_id', 'Cliente', domain=[['parent_id', '=', False]]),
    ]))
    assert script['fields'][0]['rows_from'] == [['parent_id', '=', False]]


def test_a_field_with_a_list_never_answers_that_it_found_nothing():
    """None of the areas matched: the answer is still one of the areas."""
    mod = _draft_script()
    rows, more = mod.candidates_for({}, _area_field(), 'lo que sea')
    assert len(rows) == 2
    assert more is False


def test_the_list_is_the_whole_answer_so_it_is_the_whole_search():
    """A row is not always looked up by its name, and need not be.

    Eleven business areas are called «Sales» in the table; what is read on
    screen is their analytic group. Searching that table for «Equipos de
    Iluminación» finds nobody while the row sits there on the list.
    """
    mod = _draft_script()
    field = _area_field()
    one, _more = mod.candidates_for({}, field, '[ILU] Equipos de Iluminación')
    assert [row['id'] for row in one] == [1]
    # Said in passing, the ones it turns up in.
    some, _more = mod.candidates_for({}, field, 'iluminación')
    assert [row['id'] for row in some] == [1]


def test_a_table_holding_two_different_things_lists_only_one_of_them():
    """The business areas carry a reference; the stock sales teams do not."""
    mod = _draft_script()
    seen = {}

    class Teams(object):
        def search(self, domain, limit=None):
            seen['domain'] = domain
            return self

        def __len__(self):
            return 1

        def __iter__(self):
            group = type('G', (), {'display_name': '[ILU] Equipos'})()
            row = type('R', (), {
                'id': 29, 'display_name': 'Sales',
                '__getitem__': lambda s, k: group,
            })()
            return iter([row])

    field = {'name': 'team_id', 'type': 'many2one', 'relation': 'crm.team'}
    spec = {'domain': [('referencia_corta', '!=', False)],
            'reads': 'account_analytic_group_id'}
    rows = mod.options_of({'crm.team': Teams()}, 'crm.lead', field, spec)
    assert seen['domain'] == [('referencia_corta', '!=', False)]
    # Read by the column people read, not by the one called name.
    assert rows == [{'id': 29, 'name': '[ILU] Equipos'}]
    seed = pack_seed()
    assert 'referencia_corta' in seed
    assert 'account_analytic_group_id' in seed


def test_what_is_already_filled_in_can_be_changed_by_saying_it_again():
    """Picking from a list is a shortcut, never the only door."""
    mod = _draft_script()
    script = {'model': 'crm.lead', 'fields': [
        {'name': 'name', 'label': 'Descripción', 'type': 'char',
         'relation': '', 'source': 'model'},
    ]}
    values, labels, _choices = mod.resolve(
        None, script, {'name': 'Ascensor parado'},
        {'name': 'Ascensor parado en el tercero'},
    )
    assert values['name'] == 'Ascensor parado en el tercero'
    assert labels['name'] == 'Ascensor parado en el tercero'
    assert 'draft_or_say' in _JS


def test_a_correction_is_read_against_what_the_card_already_says():
    """«El comercial es fulano, no mengano» has to know who Mengano is.

    Told only the fields, the sentence came back as a name with a «no
    mengano» stuck to the end of it, or as Mengano himself.
    """
    say = _CTRL.split('def draft_say')[1].split('\n    @http.route')[0]
    assert 'filled=labels' in say
    # Readable, which is what labels hold; ids say nothing to a model.
    assert "labels = dict(state['labels'])" in say


def test_a_field_known_by_one_word_only_never_gets_filled_in():
    """The screen says «Origen» and half the office says «fuente»."""
    mod = _draft_script()
    env = {'crm.lead': _Model(), 'utm.source': _Model()}
    script = mod.script_for(env, _Kind(add=[
        _Line('parent_id', 'Origen', aka=['fuente', 'origen'], required=False),
    ]))
    assert script['fields'][0]['also'] == ['fuente', 'origen']
    # And the seed ships one, in the source language, for a field whose
    # screen name is not the only word people use for it.
    seed = pack_seed()
    assert '<field name="aka">origin | came from</field>' in seed


def test_a_typed_default_settles_a_list_before_anybody_talks():
    """«Cliente» on the line is the source, not a word waiting to be said."""
    mod = _draft_script()
    env = {
        'crm.lead': _Model(selection=[('0', 'Baja'), ('1', 'Media')]),
        'utm.source': _Model([
            {'id': 4, 'name': 'Cliente'}, {'id': 5, 'name': 'Web'},
        ]),
    }
    script = mod.script_for(env, _Kind(add=[
        _Line('source_id', 'Source', default_value='Cliente'),
        _Line('priority', 'Priority', default_value='Baja'),
        _Line('name', 'Name'),
    ]))
    assert script['values']['source_id'] == 4
    assert script['labels']['source_id'] == 'Cliente'
    assert script['values']['priority'] == '0'
    assert script['labels']['priority'] == 'Baja'
    assert 'name' not in script['values']


def test_what_a_record_carries_can_identify_it_when_its_name_cannot():
    """«The customer in Bailén» names one as surely as by name."""
    mod = _draft_script()
    env = {'res.partner': _Model()}
    assert mod._text_fields(env, 'res.partner') == [
        'city', 'email', 'name', 'sequence_code',
    ]


# ── The same script over a record that already exists ────────────────────

class _Existing(object):
    _name = 'crm.lead'
    id = 42
    display_name = 'AV/0007 ACME'

    def __init__(self, values):
        self._values = values

    def __getitem__(self, name):
        return self._values.get(name, False)


def test_a_record_that_exists_opens_the_script_already_filled_in():
    mod = _draft_script()
    mod._engine().fields_wanted = lambda env, model, values=None: [
        {'name': 'partner_id', 'label': 'Customer', 'type': 'many2one',
         'relation': 'res.partner', 'source': 'agent'},
    ]
    mod._engine().FROM_FORM = 'form'
    mod._engine()._label_of = lambda Model, name: 'Notes'

    class _Lead(object):
        _fields = {'description': _Field('text')}

        def fields_get(self, names):
            return {names[0]: {'selection': []}}

        def search(self, domain, limit=None):
            return _Rows([])

    env = {'crm.lead': _Lead(), 'res.partner': _Model()}
    partner = _Model()
    partner.id, partner.display_name = 7, 'ACME'
    record = _Existing({'partner_id': partner, 'description': 'Left a note'})
    script = mod.script_for(
        env, _Kind(edit=[_Line('description', required=False)]), record=record,
    )

    names = [f['name'] for f in script['fields']]
    assert names == ['description']
    assert script['record'] == {'id': 42, 'name': 'AV/0007 ACME'}
    assert script['values'] == {'description': 'Left a note'}
    assert 'partner_id' not in script['values']
    # Nothing is owed on a record that is already there.
    assert script['fields'][0]['source'] == 'form'


def test_an_edit_starts_from_what_the_record_already_says():
    """A blank card would ask for the customer and the day all over again.

    It is filled on every look, not only when the button is pressed: a
    phone coming out of a pocket reads the same card.
    """
    model = (
        _ROOT / 'common' / 'models' / 'secretary_draft.py'
    ).read_text(encoding='utf-8')
    seen = model.split('def payload(')[1].split('\n    def ')[0]
    assert 'not self.touched and not self.values()' in seen
    assert 'self.keep(values=got, labels=said)' in seen


def test_writing_what_the_record_already_says_is_not_a_change():
    """A permission card asking for nothing is a card nobody should read."""
    mod = _draft_script()
    script = {'values': {'partner_id': 7, 'description': 'Old'}}
    same = {'partner_id': 7, 'description': 'Old'}
    assert mod.changed(script, same) == {}
    assert mod.changed(script, {'partner_id': 7, 'description': 'New'}) == {
        'description': 'New',
    }
    assert mod.changed(script, dict(same, __labels__={'a': 'b'})) == {}


def test_a_change_writes_the_record_and_never_re_stamps_its_kind():
    """Sent again, the subtype rewrites what its number was taken from."""
    mod = _draft_script()
    steps = mod.as_steps(None, _Kind(), {'description': 'New'}, record_id=42)
    assert steps == [{
        'op': 'write', 'model': 'crm.lead',
        'ids': [42], 'values': {'description': 'New'},
    }]


def test_the_code_finds_the_record_and_is_never_written():
    """The closing line names it. Writing it would restamp the reference."""
    mod = _draft_script()
    kind = _Kind(edit=[_Line('sequence_code', required=False)])
    kind._edit.done_line = 'Notice {sequence_code} updated'
    steps = mod.as_steps(
        None, kind,
        {'sequence_code': 'AV/1', 'name': 'New'},
        record_id=42,
    )
    assert steps[0]['values'] == {'name': 'New'}
    script = {
        'values': {'sequence_code': 'AV/1', 'name': 'Old'},
        'fields': [
            {'name': 'sequence_code', 'locked': True},
            {'name': 'name', 'locked': False},
        ],
    }
    assert mod.changed(script, {
        'sequence_code': 'AV/2', 'name': 'New',
    }) == {'name': 'New'}


def test_clearing_any_field_is_measured_against_the_last_value():
    """Dropping the key is a clear. It is not the same as a blank default."""
    mod = _draft_script()
    script = {
        'values': {'partner_id': 7, 'description': 'Old', 'priority': '1'},
        'fields': [
            {'name': 'partner_id', 'required': True},
            {'name': 'description', 'required': False},
            {'name': 'priority', 'required': False},
        ],
    }
    assert mod.changed(script, {
        'description': 'Old', 'priority': '1',
    }) == {'partner_id': False}
    assert mod.emptied_required(script, {
        'description': 'Old', 'priority': '1',
    }) == ['partner_id']
    assert mod.changed(script, {
        'partner_id': 7, 'priority': '1',
    }) == {'description': False}
    assert mod.emptied_required(script, {
        'partner_id': 7, 'priority': '1',
    }) == []
    assert mod.changed(script, {
        'partner_id': 7, 'description': 'Old',
    }) == {'priority': False}


def test_finding_one_is_every_field_that_was_said():
    """Customer and code together, not customer or code."""
    mod = _draft_script()
    fields = [
        {'name': 'sequence_code', 'type': 'char'},
        {'name': 'partner_id', 'type': 'many2one'},
        {'name': 'name', 'type': 'char'},
    ]
    domain = mod._and_domain(
        fields,
        {'sequence_code': 'Aviso/2026/1', 'partner_id': 7},
    )
    assert ('sequence_code', 'ilike', 'Aviso/2026/1') in domain
    assert ('partner_id', '=', 7) in domain
    assert not any(leaf[0] == 'name' for leaf in domain)


def test_the_ones_still_open_are_looked_through_first():
    """What is meant is almost always this week's, not one from 2019."""
    mod = _draft_script()
    tried = []

    def _search(env, model, needles, fields=None, domain=None, limit=None):
        tried.append(domain)
        return [{'id': 1, 'name': 'Old one'}] if domain is None else []

    mod._text_fields = lambda env, model: ['name']
    import sys as _sys
    import types as _types
    fake = _types.ModuleType('odoo.addons.pns_ai_mcp.utils.name_affinity')
    fake.search_by_affinity = _search
    _sys.modules['odoo.addons.pns_ai_mcp.utils.name_affinity'] = fake

    kind = _Kind(open_domain=[('active', '=', True)])
    rows, more = mod.find_records({'crm.lead': object()}, kind, 'acme')
    # The open ones asked for first, everything else only after they fail.
    assert tried == [[('active', '=', True)], None]
    assert rows == [{'id': 1, 'name': 'Old one'}]
    assert more is False


def test_one_match_is_settled_and_several_are_asked():
    mod = _draft_script()
    script = {'fields': [
        {'name': 'partner_id', 'label': 'Customer', 'type': 'many2one',
         'relation': 'res.partner', 'source': 'agent'},
        {'name': 'name', 'label': 'Subject', 'type': 'char',
         'relation': '', 'source': 'model'},
    ]}
    rows = {'acme': [{'id': 7, 'name': 'ACME'}],
            'lopez': [{'id': 1, 'name': 'Lopez A'}, {'id': 2, 'name': 'Lopez B'}]}
    mod.candidates_for = lambda env, field, said, **kw: (rows[said], False)

    values, labels, choices = mod.resolve(
        None, script, {}, {'partner_id': 'acme', 'name': 'Broken lift'},
    )
    assert values['partner_id'] == 7
    assert labels['partner_id'] == 'ACME'
    assert values['name'] == 'Broken lift'
    assert not choices

    values, labels, choices = mod.resolve(
        None, script, {}, {'partner_id': 'lopez'},
    )
    # Two of them: nothing is chosen for the user.
    assert 'partner_id' not in values
    assert choices[0]['field'] == 'partner_id'
    assert len(choices[0]['rows']) == 2


def test_the_form_asks_but_does_not_block():
    """Dictating every picker of a form is worse than finishing it on screen."""
    mod = _draft_script()
    script = {'fields': [
        {'name': 'partner_id', 'label': 'Customer', 'type': 'many2one',
         'relation': 'res.partner', 'source': 'agent'},
        {'name': 'team_id', 'label': 'Team', 'type': 'many2one',
         'relation': 'crm.team', 'source': 'form'},
    ]}
    assert mod.still_missing(script, {}) == ['partner_id']
    assert mod.still_missing(script, {'partner_id': 7}) == []
    # Named on the closing line: shown, never owed.
    script['fields'].append({
        'name': 'sequence_code', 'label': 'Code', 'type': 'char',
        'relation': '', 'source': 'model', 'locked': True,
    })
    assert mod.still_missing(script, {}) == ['partner_id']


def test_the_plan_carries_the_kind_and_not_the_bookkeeping():
    mod = _draft_script()
    steps = mod.as_steps(
        None, _Kind(), {'partner_id': 7, '__labels__': {'partner_id': 'ACME'}},
    )
    assert steps == [{
        'op': 'create', 'model': 'crm.lead',
        'values': {'sub_type': 'notice', 'partner_id': 7},
    }]


def test_nothing_is_written_until_the_script_is_finished():
    """A screen left half done leaves no half record behind."""
    say = _CTRL.split("def draft_say(")[1].split('\n    @http.route')[0]
    for written in ('.create(', '.write(', 'request_safe_plan'):
        assert written not in say
    made = _CTRL.split('def draft_create(')[1].split('\n    @http.route')[0]
    # Not created here either: proposed, and a person authorises it.
    assert 'request_safe_plan' in made
    assert "'error': 'incomplete'" in made


def test_no_code_in_the_walkie_says_what_a_notice_is():
    """The scripts ship as records; the engine still knows none of them.

    The seed is a data file, which is a thing an instance can read, edit
    and take out. A table name written into the engine or into the phone
    would be none of those.
    """
    for text in (_KIND, _CTRL, _JS):
        assert 'crm.lead' not in text
        assert 'sub_type' not in text
    seed = pack_seed()
    assert 'crm.lead' in seed
    assert '<field name="key">notice</field>' in seed
    assert 'notice-add' not in seed


def test_a_column_belongs_on_the_plantilla():
    """The pack used to publish its area on boot. The walkie seed asks it now."""
    seed = pack_seed()
    assert 'field_name">team_id' in seed
    assert 'referencia_corta' in seed
    assert 'account_analytic_group_id' in seed
    assert 'def secretary_script_lines' not in _PACK_LEAD
    assert 'def secretary_draft_kinds' not in _PACK_LEAD
    ext = _ROOT.parent / 'pns_partner_ext' / 'common' / 'models' / 'crm_lead.py'
    if ext.is_file():
        assert 'def secretary_script_lines' not in ext.read_text(encoding='utf-8')


def test_the_order_of_the_deploy_does_not_decide_if_the_buttons_are_there():
    """Asked from a data file, this module loads first and finds nobody.

    It does not depend on whoever owns the records, so Odoo loads it
    earlier: the list came out empty and took the rows of the update before
    it with it. `_register_hook` runs once everything is in.
    """
    assert "DRAFT_KINDS_HOOK = 'secretary_draft_kinds'" in _KIND
    assert 'def _register_hook' in _KIND
    hook = _KIND.split('def _register_hook')[1].split('\n    @api.model')[0]
    assert 'self._refresh_from_models()' in hook
    assert 'except Exception' in hook  # never worth a failed boot
    refresh = _KIND.split('def _refresh_from_models')[1]
    assert 'self.env.registry.models' in refresh
    # And no data file asks for it at the wrong moment any more.
    assert not (_ROOT / 'common' / 'data' / 'secretary_draft_kinds.xml').exists()
    assert not pack_files('common/data/*draft_kinds.xml')
    assert 'refresh_from_models' not in _PACK_LEAD


def test_it_only_writes_when_something_really_changed():
    """This runs on every boot; a write on each one is a write for nothing."""
    refresh = _KIND.split('def _refresh_from_models')[1]
    assert 'any(row[name] != value for name, value in written.items())' in refresh


def test_an_option_nobody_publishes_any_more_goes_away():
    refresh = _KIND.split('def _refresh_from_models')[1]
    assert "('key', 'not in', list(published.keys()))" in refresh
    assert 'stale.unlink()' in refresh


def test_the_microphone_is_open_while_the_script_is():
    """Without AI the microphone is closed, not gone."""
    paint = _JS.split('function paintTalk(')[1].split('\n    function ')[0]
    assert 'talkShut()' in paint
    shut = _JS.split('function talkShut(')[1].split('\n    function ')[0]
    assert "flavourNow() === 'plain' && !draft" in shut
    # And what is said lands on the script, not on a turn.
    assert 'if (text && draft)' in _JS
    assert 'draftSay(text)' in _JS


def test_the_script_is_in_the_thread_and_not_over_the_talk_pill():
    """A card with a backdrop would cover the button it is asking you to use."""
    assert 'els.log.appendChild(card)' in _JS
    assert 'draft-card' in _CSS
    assert 'showLayer' not in _JS.split('function paintDraft(')[1].split('\n    }')[0]


def test_the_only_decision_on_the_card_is_to_stop():
    """Everything else is said out loud; a button would be a second way."""
    paint = _JS.split('function paintDraft(')[1].split('\n    }')[0]
    assert "t('cancel', 'Cancel')" in paint
    assert 'draft_create' not in _JS
    # And it closes itself when nothing is owed.
    done = _JS.split('function draftDone(')[1].split('\n    }')[0]
    assert '(draft.missing || []).length' in done
    assert 'draftCreate()' in done


# ── Changing one that already exists ─────────────────────────────────────

def test_creating_and_listing_are_the_two_buttons():
    """Changing is the pencil on a row, not a third button."""
    jobs = _JS.split('function fabJobs(')[1].split('\n    /**')[0]
    assert 'kind.make !== false' in jobs
    assert 'kind.list' in jobs
    assert 'findDraft(kind)' not in jobs
    assert jobs.index('openDraft(kind.key)') < jobs.index('openList(kind)')
    # And neither is offered where the right for it is not given.
    offered = _KIND.split('def offered_to')[1].split('\n    @api.model')[0]
    assert "has_group('pns_ai_mcp.group_ai_writer')" in offered
    assert "for right in ('create', 'write', 'read')" in offered
    assert "'list': button" in offered
    assert "'add_said'" in offered
    assert 'headings()' in offered
    assert 'pwa_lang(' in offered
    assert 'with_context(lang=lang)' in offered
    assert '_code(' in offered
    assert 'lang=False' in offered
    assert 'def _phone_env(' in _CTRL
    session = _CTRL.split('def session_get')[1].split('\n    @http.route')[0]
    assert '_phone_env(env)' in session
    assert "payload['tickets']" not in session
    assert "payload['captures'] = _captures_for(env)" in session
    # A job with no script behind it is a button onto nothing.
    assert "kind.template_for(JOB_EDIT).asked_lines()" in offered
    assert "kind.template_for(JOB_ADD).asked_lines()" in offered


def test_changing_opens_the_list_filter_to_pick_one():
    """The same filter as a list; Accept searches; one tap, then Accept."""
    found = _JS.split('function findDraft')[1].split('\n    /**')[0]
    assert 'openList(kind, { pick: true })' in found
    assert 'justWritten' not in found
    assert 'finding: true' not in found
    opened = _JS.split('async function openList(')[1].split(
        '\n    async function listSay',
    )[0]
    assert 'pick: pick' in opened
    assert 'fresh=True' in _CTRL.split('def list_open(')[1].split('def list_say(')[0]
    opened_card = _CTRL.split('def draft_script(')[1].split('def list_open(')[0]
    assert 'fresh = bool(rid)' in opened_card
    assert 'fresh=fresh' in opened_card
    assert "'/secretary/list/open'" in opened
    door = _CTRL.split('def list_open(')[1].split('\n    @http.route')[0]
    assert "payload.get('pick')" in door
    assert 'PICKING' in door
    run = _CTRL.split('def list_run(')[1].split('\n    @http.route')[0]
    assert 'is_picking' in run
    assert 'picked_rows' in run
    assert 'table_html' in run
    assert 'limit_of(env, \'list\')' in run
    pick = _JS.split('function paintPickOne(')[1].split('\n    function ')[0]
    assert 'is-picked' in pick
    assert 'openDraft' not in pick
    assert 'foldWrap(list' in pick
    assert '.draft-rows button.is-picked' in _CSS


def test_a_row_or_a_finished_card_opens_the_edit_and_skips_the_filter():
    """The pencil opens the edit. The Odoo link and the card text do not.
    A card someone has spoken to asks first.
    """
    armed = _JS.split('function armListEdit(')[1].split('\n    function ')[0]
    assert 'editPencil' in armed
    assert 'cell.appendChild(btn)' in armed
    assert 'openRecordForEdit(key, id)' in armed
    assert 'spotRow(row)' in armed
    assert 'spotRow(row, true)' in armed
    trace = _JS.split('function armTraceEdit(')[1].split('\n    function ')[0]
    assert 'record.key' in trace
    assert 'editPencil' in trace
    assert "on(li, 'click'" not in trace
    ask = _JS.split('function openRecordForEdit(')[1].split('\n    function ')[0]
    pending = _JS.split('function editIsPending(')[1].split('\n    function ')[0]
    assert 'editIsPending()' in ask
    assert 'if (listDraft) holdList()' in ask
    assert 'unholdList()' in _JS.split('function closeDraft(')[1].split('function closeList')[0]
    assert 'unholdList()' in _JS.split('function releaseDraft(')[1].split('\n    /**')[0]
    assert 'listDraft.leavePlace = true' in _JS.split('function unholdList(')[1].split('\n    function ')[0]
    head = _JS.split('function holdListHead(')[1].split('\n    function ')[0]
    assert 'listDraft.leavePlace' in head
    paint = _JS.split('function paintListFilter(')[1].split('function holdListHead')[0]
    assert 'const place = (listDraft.leavePlace && box) ? box.scrollTop : null' in paint
    assert 'if (place != null && box) box.scrollTop = place' in paint
    assert 'draft.touched' in pending
    row = _JS.split('function draftRow(')[1].split('\n    function ')[0]
    assert 'field.listable' in row
    assert row.find('field-list') < row.find('field-clear')
    assert 'function openFieldList(' in _JS
    asked = (
        _ROOT / 'common' / 'utils' / 'draft_script.py'
    ).read_text(encoding='utf-8')
    assert "'listable': bool(line.listable)" in asked
    assert 'draft.sent' in pending
    assert 'listDraft' not in pending
    assert "t('leave_card'" in ask
    assert "'key': kind.key" in _CTRL.split('def _record_for_draft(')[1].split('\ndef ')[0]


def test_talk_fab_and_pencils_wait_while_the_phone_works():
    """A second gesture while a write is in the air has no cheap path.

    A notice or list on screen owns the round button until it is saved
    or cancelled. A ticket pile does not.
    """
    lock = _JS.split('function phoneWorking(')[1].split('\n    function ')[0]
    assert 'turnBusy || turnAbort || transcribing' in lock
    assert 'draft.busy' in lock
    assert 'listDraft.busy' in lock
    paint = _JS.split('function paintTalk(')[1].split('function speakOut')[0]
    assert 'phoneWorking()' in paint
    assert 'paintHands()' in paint
    assert '.edit-pencil' in _JS.split('function paintHands(')[1].split('\n    function ')[0]
    assert 'open-odoo' not in paint
    down = _JS.split("on(els.talk, 'pointerdown'")[1].split('});')[0]
    assert 'if (turnBusy || turnAbort) return' in down
    assert 'if (phoneWorking()) return' in down
    assert 'handsHeld()' not in down
    fab = _JS.split("on(els.fabMain, 'click'")[1].split('});')[0]
    assert 'if (cardWaiting()) return' in fab
    paint_hands = _JS.split('function paintHands(')[1].split('\n    function ')[0]
    assert 'const fabOff = cardWaiting()' in paint_hands
    assert 'els.fabMain.disabled = fabOff' in paint_hands
    kinds = _JS.split("on(head, 'click'")[1].split('});')[0]
    assert 'if (cardWaiting()) return' in kinds
    assert 'if (kind.capture)' in kinds
    assert 'function scriptHoldsAudio(' not in _JS
    pencil = _JS.split('function editPencil(')[1].split('\n    function ')[0]
    assert 'pencilBlocked(btn)' in pencil
    assert 'list-pencil' in pencil
    assert 'if (handsHeld()) return' not in pencil
    held = _JS.split('function handsHeld(')[1].split('\n    function ')[0]
    assert 'phoneWorking()' in held
    assert 'cardWaiting()' in held
    waiting = _JS.split('function cardWaiting(')[1].split('\n    function ')[0]
    assert 'draft || listDraft' in waiting
    assert 'paintTalk();' in _JS.split('function draftSays(')[1].split('\n    function ')[0]
    assert 'paintTalk();' in _JS.split('function draftTells(')[1].split('\n    function ')[0]
    assert '.fab-main:disabled' in _CSS
    assert '.edit-pencil:disabled' in _CSS


def test_finding_uses_the_select_script_empty():
    """The list filter is also how a change finds which record it is."""
    mod = _draft_script()
    env = {'crm.lead': _Model(), 'res.partner': _Model()}
    kind = _Kind(
        add=[_Line('name', 'Descripción')],
        edit=[_Line('city', 'Ciudad', default_value='Madrid')],
    )
    kind._select = _Template([
        _Line('sequence_code', 'Code', required=False),
        _Line('__from__', 'From', required=False, reads='create_date'),
        _Line('__to__', 'To', required=False, reads='create_date'),
    ])
    blank = mod.script_for(env, kind, job='list-select')
    assert [field['name'] for field in blank['fields']] == [
        'sequence_code', '__from__', '__to__',
    ]
    assert blank['values'] == {}
    assert blank.get('record') is None
    # Without a select, looking still uses the edit script.
    kind._select = None
    fallback = mod.script_for(env, kind, job='edit')
    assert [field['name'] for field in fallback['fields']] == ['city']


def test_the_record_is_picked_and_never_guessed():
    """Opening the wrong one turns the next sentence into somebody else's."""
    pick = _JS.split('function paintPickOne(')[1].split('\n    function ')[0]
    assert 'listDraft.picked = row.id' in pick
    assert 'openDraft' not in pick
    run = _JS.split('async function listRun(')[1].split('\n    /**')[0]
    assert 'listDraft.picked' in run
    assert 'openDraft(key, rid)' in run
    assert 'paintListResult(data.html, data)' in run
    assert 'closeList()' in run
    listed = run.split('paintListResult(data.html, data)')[1]
    assert 'closeList()' not in listed
    assert 'paintListFilter()' in listed
    assert 'paintTalk()' in _JS.split('function paintListFilter(')[1].split('\n    /**')[0]
    paint = _JS.split('function paintListFilter(')[1].split('\n    /**')[0]
    assert 'askCancelList' in paint
    cancel_list = _JS.split('function askCancelList(')[1].split('\n    function ')[0]
    assert 'parkList()' in cancel_list
    assert 'askConfirm' not in cancel_list
    assert "on(no, 'click', function () { closeList(); })" not in paint
    # One hit is that record. Asking which of one is a second confirmation.
    assert 'rows.length === 1' in run
    assert 'openDraft(key, rows[0].id)' in run
    assert "listDraft.note = t('pick_one'" not in run
    # List searches as soon as the filter is complete. Edit keeps Accept.
    said = _JS.split('async function listSay(')[1].split('\n    function paintListResult')[0]
    assert '!data.picking && data.touched && data.waiting' in said
    assert 'listRun()' in said
    opened = _JS.split('async function openList(')[1].split(
        '\n    async function listSay',
    )[0]
    assert '!pick && data.waiting' in opened
    assert 'listRun()' in opened
    painted = _JS.split('function paintListFilter(')[1].split('\n    /**')[0]
    assert 'if (listDraft.picking)' in painted
    accept = painted.split('if (listDraft.picking)')[-1]
    assert "t('accept', 'Accept')" in accept


def test_a_record_this_user_cannot_write_opens_nothing():
    """A script over it would be a card full of somebody else's data."""
    got = _CTRL.split('def _draft_record(')[1].split('\ndef ')[0]
    assert "check_access(record, 'write')" in got
    assert 'unknown_record' in _CTRL.split('def draft_script(')[1].split(
        '\n    @http.route',
    )[0]
    # Asked again on every look, and not once when the card was opened: a
    # card full of somebody else's data outlives the day they took that
    # right away.
    model = (
        _ROOT / 'common' / 'models' / 'secretary_draft.py'
    ).read_text(encoding='utf-8')
    seen = model.split('def payload(')[1]
    assert "check_access(found, 'write')" in seen


def test_nothing_closes_a_change_until_something_changed():
    """It owes nothing from the start, so «nothing owed» cannot be the end."""
    done = _JS.split('function draftDone(')[1].split('\n    }')[0]
    assert '(draft.missing || []).length' in done
    assert 'draft.record && !draft.touched' in done
    assert 'draft.touched = true' in _JS
    # And the server drops a write that says what the record already says.
    made = (
        _ROOT / 'common' / 'models' / 'secretary_draft.py'
    ).read_text(encoding='utf-8')
    proposed = made.split('def proposal(')[1].split('\n    def ')[0]
    assert 'changed(script, values)' in proposed
    assert 'emptied_required(script, values)' in proposed
    assert "'unchanged'" in proposed
    create = _JS.split('function draftCreate(')[1].split('\n    function ')[0]
    assert "data.error === 'unchanged'" in create
    assert "t('draft_unchanged', 'Nothing changed.')" in create
    assert "_('Nothing changed.')" in (
        _ROOT / 'common' / 'utils' / 'pwa_ui.py'
    ).read_text(encoding='utf-8')


def test_an_empty_field_on_an_existing_record_is_not_a_gap():
    """«Missing» about it reads as a script that will never close."""
    row = _JS.split('function draftRow(')[1].split('\n    }')[0]
    assert 'is-free' in row
    assert 'card.record' in row
    assert 'field.required' in row
    assert 'field.locked' in row
    assert "field.source === 'form'" not in row
    assert '.draft-field.is-free' in _CSS
    assert '.draft-field.is-owed .draft-name::after' in _CSS
    names = _CSS.split('.draft-name {')[1].split('}')[0]
    assert 'var(--ai)' in names
    assert 'var(--muted)' not in names


def test_a_card_that_does_not_move_reads_as_a_dead_one():
    assert 'draft_placing' in _JS
    assert 'draft_making' in _JS
    # The transcription is said on the card too, where you are looking.
    assert "if (draft) draftSays('transcribing'" in _JS
    assert '.draft-spin' in _CSS
    assert '@keyframes draft-turn' in _CSS


def test_the_head_says_what_is_being_created_and_is_translated():
    ui = (_ROOT / 'common' / 'utils' / 'pwa_ui.py').read_text(encoding='utf-8')
    assert "'draft_head_new': 'New %s'" in ui
    assert "'draft_head_edit': 'Edit %s'" in ui
    for cat in (
        _ROOT / 'stacks' / 'owl1' / 'pns_secretary' / 'i18n' / 'es.po',
        _ROOT / 'stacks' / 'owl2' / 'pns_secretary' / 'i18n' / 'es.po',
    ):
        said = cat.read_text(encoding='utf-8')
        assert 'msgstr "Nuevo %s"' in said
        assert 'msgstr "Editar %s"' in said


def test_the_owner_of_the_record_can_name_the_card_itself():
    """«Nuevo oportunidad» is wrong and no rule here knows that it is."""
    assert 'def headings(' in _KIND
    # The word on top of the card and the one that closes it belong to the
    # script for that job, so creating and changing say their own.
    assert "(JOB_ADD, 'new', 'created')" in _KIND
    assert "(JOB_EDIT, 'edit', 'updated')" in _KIND
    assert "'heading': heads.get('new') or ''" in _KIND
    assert "'done_line': heads.get('updated') or ''" in _KIND
    script = (
        _ROOT / 'common' / 'utils' / 'draft_script.py'
    ).read_text(encoding='utf-8')
    assert "'heads': kind.headings()" in script
    paint = _JS.split('function paintDraft')[1].split('\n    function ')[0]
    assert 'heads.edit ||' in paint
    assert 'heads.new ||' in paint


def test_a_refused_plan_is_not_read_as_a_done_one():
    """It closed the script and nothing ever appeared: the worst failure."""
    made = _CTRL.split('def draft_create(')[1].split('\n    @http.route')[0]
    assert "if not (result or {}).get('success')" in made
    assert "(result or {}).get('error')" in made
    # And the phone only closes the script on a real yes.
    create = _JS.split('async function draftCreate(')[1].split('\n    }')[0]
    assert "data.status === 'ok'" in create
    assert 'draftStopped(data && data.error)' in create
    # Owed fields are said by name. The generic retry hid them.
    assert create.index('draft.missing = data.missing') < create.index('draftWaits()')


def test_the_card_is_never_silent():
    """A card with nothing written on it reads as one that died."""
    waits = _JS.split('function draftWaits(')[1].split('\n    }')[0]
    assert 'draft_owed' in waits
    assert 'draft_owed_more' in waits
    assert 'owed.length === 1' in waits
    assert 'field.label' in waits
    stopped = _JS.split('function draftStopped(')[1].split('\n    }')[0]
    assert "t(\n            'draft_failed'" in stopped or 'draft_failed' in stopped
    # Nothing heard, nothing created, nothing transcribed: all of them say so.
    assert 'if (draft) draftStopped(why)' in _JS
    assert 'draft_unplaced' in _JS


def test_a_provider_that_is_down_is_said_and_not_swallowed():
    src = engine_file('common/utils/spoken_fields.py').read_text(encoding='utf-8')
    split = src.split('def split_sentence')[1]
    assert 'except Exception:' in split
    # From the phone it looks the same as a sentence that fits nowhere, and
    # both mean the same thing: say it again.
    assert 'draft_unplaced' in _JS
    assert "if (!(data.heard || []).length)" in _JS


def test_a_field_can_be_called_what_it_is_called_here():
    """«Opportunity» on the script of a notice reads as the wrong thing."""
    mod = _draft_script()
    mod._engine()._label_of = lambda Model, name: 'Opportunity'
    env = {'crm.lead': _Model()}
    script = mod.script_for(env, _Kind(add=[_Line('name', 'Descripción')]))
    assert script['fields'][0]['label'] == 'Descripción'
    # Left blank, the model's own name for it stands.
    plain = mod.script_for(env, _Kind(add=[_Line('name')]))
    assert plain['fields'][0]['label'] == 'Opportunity'
    for stack, name in (('owl1', 'es.po'), ('owl2', 'es.po')):
        po = (
            _ROOT / 'stacks' / stack / 'pns_secretary' / 'i18n' / name
        ).read_text(encoding='utf-8')
        assert 'msgstr "Descripción"' in po
        assert 'msgid "Name"' in po
        assert 'msgstr "Nombre"' in po
    # The seed names the line. English there; the catalogs do the rest.
    assert '<field name="label">Name</field>' in pack_seed()


def test_a_field_change_rewrites_the_same_plan():
    """Emptying a field is not «validate». The card is whatever it is now.

    The authorisation keeps its id. Cancelling it would be a decision
    the person did not make.
    """
    model = (
        _ROOT / 'common' / 'models' / 'secretary_draft.py'
    ).read_text(encoding='utf-8')
    assert 'def rewrite_pending' in model
    assert 'def align_plan' not in model
    assert 'def release_plan' not in model
    assert 'cancel_by_user' not in model
    cleared = model.split('def clear_field')[1].split('\n    def ')[0]
    assert 'self.delete_pending_row(code)' in cleared
    assert cleared.index('self.delete_pending_row(code)') < cleared.index('self.keep(')
    assert 'op.unlink()' not in model
    drop = model.split('def delete_pending_row')[1].split('\n    def ')[0]
    assert 'registry.cursor()' in drop
    assert '_notify_safe_plan_hosts' not in drop
    note = model.split('def _attention_note')[1].split('\n    def ')[0]
    assert 'if self.verification_id:' in note
    assert 'if self.touched:' not in note
    said = _CTRL.split('def draft_say(')[1].split('\n    @http.route')[0]
    assert 'draft.align_plan()' not in said
    assert 'draft.delete_pending_row(code)' in said
    assert said.index('draft.delete_pending_row(code)') < said.index('draft.keep(')
    assert 'draft.release_plan()' not in said
    propose = _CTRL.split('def _propose_draft(')[1].split('\n    @http.route')[0]
    assert 'replace_verification_id=' in propose
    assert 'showDraft(data, true)' in _JS
    done = _JS.split('function draftDone(')[1].split('\n    }')[0]
    assert '(draft.missing || []).length' in done


def test_a_database_not_updated_yet_still_opens():
    """Code copied, columns not there: the failed read stays in its savepoint."""
    hook = _KIND.split('def _register_hook')[1].split('\n    @api.model')[0]
    assert hook.index('try:') < hook.index('self.env.cr.savepoint()')
    assert hook.index('self.env.cr.savepoint()') < hook.index('self._refresh')
