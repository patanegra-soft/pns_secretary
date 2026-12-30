# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""The scripts as records a module ships.

They used to be built by asking every model what it could start, which
meant the words on a Spanish screen lived in a module that owns no
records. Now the walkie ships them in its own language and the catalogs
do the rest. What the FAB asks is this file, not a hook on boot.
"""
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT / 'common'))

from utils.placeholders import (  # noqa: E402
    KNOWN,
    fill,
    holds_token,
    kept_as_is,
    legend,
    named_in,
    tokens,
)
from utils.script_seed import fingerprint, lines_of, read_seed  # noqa: E402

from _pack import PACK, SEED_PATH as _SEED_PATH, needs_pack, pack_seed  # noqa: E402

_SEED = _SEED_PATH.read_text(encoding='utf-8') if _SEED_PATH else ''
_TPL = (
    _ROOT / 'common' / 'models' / 'secretary_script_template.py'
).read_text(encoding='utf-8')
_KIND = (
    _ROOT / 'common' / 'models' / 'secretary_draft_kind.py'
).read_text(encoding='utf-8')
_UI = (_ROOT / 'common' / 'utils' / 'pwa_ui.py').read_text(encoding='utf-8')


def _records(model):
    root = ET.parse(_SEED_PATH).getroot()
    return [r for r in root.findall('record') if r.get('model') == model]


@needs_pack
def test_the_seed_ships_the_two_kinds_and_their_scripts():
    kinds = _records('secretary.draft.kind')
    assert {r.get('id') for r in kinds} == {'kind_notice', 'kind_opportunity'}
    scripts = _records('secretary.script.template')
    keys = set()
    for row in scripts:
        for field in row.findall('field'):
            if field.get('name') == 'key':
                keys.add(field.text)
    assert keys == {'notice', 'opportunity'}
    for row in scripts:
        assert not any(
            field.get('name') == 'name' for field in row.findall('field')
        )
    # Secretary ships none. The pack loads it, or this instance has no button.
    for stack in ('owl1', 'owl2', 'owl3'):
        manifest = (
            _ROOT / 'stacks' / stack / 'pns_secretary' / '__manifest__.py'
        ).read_text(encoding='utf-8')
        assert 'secretary_script_seed.xml' not in manifest
    # The pack runs on its own series: only the stacks it has.
    for stack in ('owl1', 'owl2'):
        pack = (
            PACK / 'stacks' / stack / PACK.name / '__manifest__.py'
        ).read_text(encoding='utf-8')
        assert "'data/secretary_script_seed.xml'" in pack


@needs_pack
def test_the_seed_is_in_the_source_language_and_the_words_are_translated():
    """A product module cannot ship Spanish, and a walkie is all words."""
    for spanish in (
        'Descripción', 'Comercial',
        'Nombre', 'Fecha de cierre',
    ):
        assert spanish not in _SEED
    # The source named Cliente is the record the line starts on, not a label.
    assert _SEED.count('Cliente') == 2
    assert '<field name="default_value">Cliente</field>' in _SEED
    # Which is only allowed because every one of them is translatable.
    for field in ('heading', 'done_line', 'button', 'who_label', 'who_aka',
                  'from_label', 'to_label', 'everyone_aka'):
        block = _TPL.split('%s = fields.Char(' % field)[1].split(')')[0]
        assert 'translate=True' in block
    for field in ('label', 'aka', 'default_value'):
        block = _TPL.split('%s = fields.Char(' % field)[1].split(')')[0]
        assert 'translate=True' in block
    for stack, name in (('owl1', 'es.po'), ('owl2', 'es.po')):
        po = (
            _ROOT / 'stacks' / stack / 'pns_secretary' / 'i18n' / name
        ).read_text(encoding='utf-8').replace('\r\n', '\n')
        assert 'msgstr "Aviso"' in po
        assert 'msgstr "Descripción"' in po
        assert 'msgstr "Nombre"' in po
        assert 'msgstr "Fecha de cierre"' in po
        assert 'msgid "Name"' in po
        assert 'pns_secretary.tpl_notice_add' in po
        assert 'msgid "Low | Medium | High | Very High"' in po
        assert 'msgstr "Baja | Media | Alta | Muy alta"' in po
        assert 'msgid "Priority {Low,Medium,High,Very High}"' in po
        assert 'msgstr "Prioridad {Baja,Media,Alta,MuyAlta}"' in po
        assert 'msgid "Low"\nmsgstr "Baja"' in po
        assert 'msgid "Read in"' in po
        assert 'msgstr "Se lee en"' in po
        assert 'msgstr "Crear aviso"' in po
        assert 'msgstr "{sequence_code} creado con éxito"' in po
        assert 'msgstr "Modificar aviso"' in po
        assert 'msgstr "{sequence_code} modificado con éxito"' in po
        assert 'msgstr "Modificar oportunidad"' in po
        assert (
            'msgstr "{sequence_code} modificada con éxito"'
        ) in po
        assert 'msgstr "avería | incidencia | qué pasa"' in po
        assert 'msgstr "cliente | empresa"' in po
        assert 'msgstr "quién lo mandó | quién lo envió"' in po
        assert 'msgstr "asunto | de qué va"' in po
        assert 'msgid "what it is about"' in po
        assert 'msgstr "de qué va"' in po
        assert (
            'msgid "day of the visit | when to turn up"'
        ) in po
        assert (
            'msgstr "día de la visita | cuándo hay que ir"'
        ) in po
        assert 'msgid "date | expected closing"' in po
        assert 'msgstr "Comercial"' in po
        assert 'msgstr "vendedor | responsable"' in po
        assert 'msgstr "Origen"' in po
        assert 'msgstr "fuente | origen"' in po
        assert 'msgid "Source contact"' in po
        assert 'msgstr "Contacto del origen"' in po
        assert 'pns_secretary.line_notice_add_source_partner' in po
        assert 'msgid "Area"' in po
        assert 'msgstr "Área"' in po
        assert 'pns_secretary.line_notice_add_team' in po
        assert 'msgid "business area"' in po
        assert 'msgstr "área de negocio"' in po
        assert 'msgstr "Notas"' in po
        assert 'msgid "Notice list. Anything to change?"' in po
        assert 'msgstr "Seleccionar avisos"' in po
        assert 'msgid "Opportunity list. Anything to change?"' in po
        assert 'msgstr "Seleccionar oportunidades"' in po
        assert 'msgid "created from | since"' in po
        assert 'msgstr "fecha de creación desde | desde"' in po
        assert 'msgid "created until | until"' in po
        assert 'msgstr "fecha de creación hasta | hasta"' in po
        assert 'msgid "code | reference"' in po
        assert 'msgstr "código | referencia"' in po
        assert 'pns_secretary.line_notice_select_code' in po
        assert 'pns_secretary.tpl_notice_select' in po
        assert 'msgstr "Avisos"' in po
        assert 'msgid "company | contact"' in po
        assert 'msgstr "empresa | contacto"' in po
        assert 'msgid "Brace codes"' in po
        assert 'msgstr "Códigos entre llaves"' in po
        assert 'msgid "record column on the closing line"' in po
        assert 'msgstr "columna del registro en la frase de cierre"' in po
        assert 'msgid "Words in braces:"' not in po


@needs_pack
def test_fab_fields_come_from_the_plantilla():
    """A hook used to invent Área on boot. The seed is the contract now."""
    assert 'team_id' in _SEED
    assert 'source_partner_id' in _SEED
    assert "referencia_corta" in _SEED
    assert 'account_analytic_group_id' in _SEED
    assert "SCRIPT_LINES_HOOK = 'secretary_script_lines'" in _TPL
    take = _TPL.split('def take_published_lines')[1].split('\n    def ')[0]
    assert 'self.env.registry.models' in take
    assert '_hook_answers(' in take
    assert 'gone.unlink()' not in take
    answers = _TPL.split('def _hook_answers')[1].split('\n    def ')[0]
    assert 'mro()' in answers
    assert 'except Exception:' in answers
    one = _TPL.split('def _take_one_line')[1].split('\n    @api.model')[0]
    assert '.create(' not in one
    assert '.write(' not in one
    assert "('kind_id.model_name', '=', model)" in one
    join = _TPL.split('def join_words(words):')[1].split('\n\ndef ')[0]
    assert 'isinstance(words, str)' in join
    assert 'split(AKA_SEP)' in join
    assert 'provider = fields.Char(' in _TPL


def test_a_kind_that_came_from_a_data_file_is_not_swept_away():
    """Nobody publishes them through the hook any more: all six would go."""
    refresh = _KIND.split('def _refresh_from_models')[1].split('\n    def ')[0]
    assert '_came_from_a_data_file()' in refresh
    came = _KIND.split('def _came_from_a_data_file')[1].split('\n    def ')[0]
    assert "'ir.model.data'" in came


def test_the_rows_a_hook_already_made_are_adopted_not_duplicated():
    """The file would trip on the unique key and throw away hand edits."""
    adopt = _TPL.split('def adopt_by_key(')[1].split('\n\ndef ')[0]
    assert "'ir.model.data'" in adopt
    assert "'noupdate': True" in adopt
    assert 'search_count' in adopt
    # Odoo 14 never runs a three-part leftover, so it goes where -u reaches.
    for text in (_TPL, _KIND):
        init = text.split('def init(self)')[1].split('\n    @api')[0]
        assert 'adopt_by_key(' in init
    assert 'ADOPTED = {' in _TPL
    assert 'ADOPTED_KINDS = {' in _TPL


def test_the_lines_a_hook_made_are_cleared_so_the_file_does_not_double_them():
    """Adopting the script and not its lines put every field on twice.

    The lines were made in code and carry no external id, so the file
    matched nothing and laid a second set on top of the first.
    """
    init = _TPL.split("_name = 'secretary.script.template.line'")[1]
    init = init.split('def init(self)')[1].split('\n    template_id')[0]
    assert 'DELETE FROM secretary_script_template_line' in init
    # Only the six that moved, and only while a hook's fingerprint is on
    # them: another module still builds its own the old way.
    assert 'WHERE key IN %s' in init
    assert 'tuple(ADOPTED.values())' in init
    # Cleared with them, so a line added here by hand is safe for good.
    assert 'SET seed_print = NULL' in init
    assert 'information_schema.columns' in init


def test_a_new_translate_on_odoo19_is_jsonb_before_the_catalog_paints():
    """varchar ->> 'en_US' is how the last -u never finished.

    ``default_value`` grew translate=True so Restore can paint Cliente.
    Odoo 19 did not rewrite the column. The paint then read it as jsonb.
    """
    helper = _TPL.split('def promote_translated_chars')[1].split('\ndef ')[0]
    assert "jsonb_build_object('en_US'" in helper
    assert 'udt_name' in helper
    assert 'column_type' in helper
    # A token in braces is not JSON. Never cast the old text as jsonb.
    assert 'left(' not in helper
    assert '::jsonb' not in helper
    tpl_init = _TPL.split('class SecretaryScriptTemplate')[1]
    tpl_init = tpl_init.split('def init(self)')[1].split('\n    def ')[0]
    assert 'promote_translated_chars(' in tpl_init
    assert '_apply_catalog_to_seed' not in tpl_init


@needs_pack
def test_a_field_can_start_as_whoever_is_dictating():
    """The salesperson is nearly always the one holding the phone."""
    assert tokens() == ('user', 'today', 'company')
    assert holds_token('{user}')
    assert not holds_token('plain words')
    # The legend is written out from the same list, so it cannot go stale.
    said = legend()
    for name in tokens():
        assert '{%s}' % name in said
    assert '\n' in said
    assert '{sequence_code}' not in said
    assert 'def _compute_starts_as_legend' in _TPL
    body = _TPL.split('def _compute_starts_as_legend')[1].split('\n    @api')[0]
    assert 'legend(' in body
    assert 'kept_as_is' in body
    assert '{user}' not in body
    assert '{sequence_code}' not in body
    # And the seed uses it where it is worth using.
    assert '<field name="default_value">{user}</field>' in _SEED


@needs_pack
def test_the_closing_line_names_the_column_instead_of_guessing_it():
    """Guessing read whichever text column the instance filled in first."""
    line = _UI.split('def draft_done_line(')[1].split('\ndef ')[0]
    assert 'holds_token(said)' in line
    assert 'fill(env, said, record=record)' in line
    # A sentence still written the old way keeps working.
    assert "'%s' in said" in line
    # And a column that came back empty is dropped, not filled with the
    # lead's subject. That used to say «Oportunidad ampliación…».
    assert '_BRACED.sub(ref, filled, count=1)' not in line
    assert "_BRACED.sub('', filled)" in line
    assert '{sequence_code}' in _SEED
    assert kept_as_is('Notice {sequence_code} created') == ('sequence_code',)
    assert kept_as_is('Opportunity {sequence_code} updated') == ('sequence_code',)
    assert 'user' not in kept_as_is('{user} {sequence_code}')
    assert named_in('Notice {sequence_code} created') == ('sequence_code',)


def test_a_word_that_stands_for_nothing_is_left_alone():
    """A sentence with a hole in it reads as a bug with no name on it."""
    said = fill(None, 'Notice {nothing_here} created', record=None)
    assert '{nothing_here}' in said
    # And the record answers for the rest.
    class _Rec(object):
        _fields = {'sequence_code': object()}

        def __getitem__(self, name):
            return 'AV/2026/1379'

    told = fill(None, 'Notice {sequence_code} created', record=_Rec())
    assert told == 'Notice AV/2026/1379 created'
    # A sequence still sitting on its placeholder is not a reference.

    class _Slash(object):
        _fields = {'sequence_code': object()}

        def __getitem__(self, name):
            return '/'

    empty = fill(None, 'Opportunity {sequence_code} created', record=_Slash())
    assert '{sequence_code}' in empty


def test_nothing_is_read_for_a_sentence_that_mentions_nothing():
    """Reading the user to fill in a line without one is queries for nothing."""
    asked = []

    class _Env(object):
        @property
        def user(self):
            asked.append('user')
            raise AssertionError('should not be read')

    assert fill(_Env(), 'plain words') == 'plain words'
    assert not asked
    body = (
        _ROOT / 'common' / 'utils' / 'placeholders.py'
    ).read_text(encoding='utf-8').split('def stands_for')[1].split('\ndef ')[0]
    assert "if token not in tokens():" in body


def test_every_word_in_braces_says_what_it_stands_for():
    """The legend is the only place somebody learns these."""
    assert len(KNOWN) == len(tokens())
    for name, what in KNOWN:
        assert name and what
        assert name.islower()
    # A column of the record is named in braces too. It is not a third
    # copy of the model: the record answers when the sentence asks.
    assert 'sequence_code' not in tokens()


@needs_pack
def test_a_new_notice_asks_what_the_form_asks():
    """Priority and notes are on the create, and the name is the name."""
    data = read_seed(_SEED_PATH)
    fields = [
        line['values']['field_name']
        for line in lines_of(data, 'notice')
        if line['values']['field_name'] not in ('sequence_code', '__from__', '__to__')
    ]
    assert fields == [
        'name', 'partner_id', 'partner_shipping_id', 'date_deadline',
        'team_id', 'user_id',
        'source_id', 'source_partner_id', 'priority', 'stage_id', 'description',
    ]
    labels = {
        line['values']['field_name']: line['values']['label']
        for line in lines_of(data, 'notice')
        if line['values']['field_name'] not in ('sequence_code', '__from__', '__to__')
    }
    assert labels['name'] == 'Name'
    assert labels['date_deadline'] == 'Closing'
    assert labels['team_id'] == 'Area'
    assert labels['source_partner_id'] == 'Source contact'
    assert labels['priority'] == 'Priority'
    assert labels['description'] == 'Notes'
    aka = {
        line['values']['field_name']: line['values'].get('aka')
        for line in lines_of(data, 'notice')
        if line['values']['field_name'] not in ('sequence_code', '__from__', '__to__')
    }
    assert aka['priority'] == 'Baja | Media | Alta | Muy Alta'
    assert aka['partner_id'] == 'company | contact'
    assert aka['date_deadline'] == (
        'intervention date | day of the visit | when to turn up'
    )
    assert aka['name'] == 'breakdown | fault | what happened'
    assert not aka['source_partner_id']
    by_name = {line['values']['field_name']: line['values']
               for line in lines_of(data, 'notice')
        if line['values']['field_name'] not in ('sequence_code', '__from__', '__to__')}
    assert by_name['user_id'].get('required') is True
    assert by_name['user_id'].get('default_value') == '{user}'
    assert by_name['team_id'].get('required') is True
    assert by_name['team_id'].get('domain') == "[('referencia_corta', '!=', False)]"
    assert by_name['team_id'].get('reads') == 'account_analytic_group_id'
    assert by_name['team_id'].get('listable') is True
    assert by_name['priority'].get('listable') is True
    assert by_name['stage_id'].get('listable') is True
    assert by_name['stage_id']['label'] == 'Etapa'
    assert by_name['stage_id'].get('default_value') == 'Nueva'
    assert by_name['stage_id'].get('in_search') is True
    assert by_name['partner_id'].get('in_search') is True
    assert by_name['source_id'].get('listable') is True
    assert by_name['user_id'].get('in_search') is True
    assert by_name['source_id'].get('required') is True
    assert by_name['source_id'].get('default_value') == 'Cliente'
    assert by_name['priority'].get('default_value') == 'Baja'
    assert "string='Read in'" in _TPL
    opp = {
        line['values']['field_name']: line['values']['label']
        for line in lines_of(data, 'opportunity')
        if line['values']['field_name'] not in ('sequence_code', '__from__', '__to__')
    }
    assert opp['name'] == 'Name'
    assert opp['team_id'] == 'Area'
    assert opp['source_partner_id'] == 'Source contact'
    assert opp['priority'] == 'Priority'
    assert opp['description'] == 'Notes'
    opp_aka = {
        line['values']['field_name']: line['values'].get('aka')
        for line in lines_of(data, 'opportunity')
        if line['values']['field_name'] not in ('sequence_code', '__from__', '__to__')
    }
    assert opp_aka['date_deadline'] == (
        'intervention date | day of the visit | when to turn up'
    )
    assert opp_aka['name'] == 'breakdown | fault | what happened'
    assert opp_aka['partner_id'] == 'company | contact'
    assert not opp_aka['source_partner_id']
    opp_vals = {
        line['values']['field_name']: line['values']
        for line in lines_of(data, 'opportunity')
        if line['values']['field_name'] not in ('sequence_code', '__from__', '__to__')
    }
    assert opp_vals['user_id'].get('required') is True
    assert opp_vals['source_id'].get('required') is True
    assert opp_vals['source_id'].get('default_value') == 'Cliente'
    assert [
        line['values']['field_name']
        for line in lines_of(data, 'opportunity')
        if line['values']['field_name'] not in ('sequence_code', '__from__', '__to__')
    ] == [
        'name', 'partner_id', 'partner_shipping_id', 'date_deadline',
        'team_id', 'user_id',
        'source_id', 'source_partner_id', 'priority', 'stage_id', 'description',
    ]


def test_folding_the_jobs_does_not_stop_on_an_empty_model():
    """An empty recordset is false, so ``if not Kind`` never touched a row."""
    fold = _TPL.split('def fold_kind_scripts')[1].split('\n    def ')[0]
    assert 'if not Kind' not in fold
    assert 'Kind.search([])' in fold
    # A line cannot be united with an empty template. That is the -u that
    # never finishes: template().union(template.line).
    assert "env['secretary.script.template.line']" in fold
    assert 'bounds = self.browse()' not in fold
    line_init = _TPL.split("_name = 'secretary.script.template.line'")[1]
    line_init = line_init.split('def init(self)')[1].split('\n    template_id')[0]
    assert 'fold_kind_scripts()' in line_init
    # A fresh install builds this table before the kinds' one: the search
    # stopped the install on every series.
    guard = line_init.split('fold_kind_scripts()')[0]
    assert 'information_schema.tables' in guard
    assert "env['secretary.draft.kind']._table" in guard


@needs_pack
def test_an_edit_is_the_add_with_the_code_first():
    """The one script keeps the code first. Create skips that line."""
    data = read_seed(_SEED_PATH)
    add_fields = [
        'name', 'partner_id', 'partner_shipping_id', 'date_deadline',
        'team_id', 'user_id',
        'source_id', 'source_partner_id', 'priority', 'stage_id', 'description',
    ]
    for key in ('notice', 'opportunity'):
        lines = lines_of(data, key)
        names = [line['values']['field_name'] for line in lines]
        assert names[:1] == ['sequence_code']
        asked = [
            name for name in names
            if name not in ('sequence_code', '__from__', '__to__')
        ]
        assert asked == add_fields
        by_name = {line['values']['field_name']: line['values'] for line in lines}
        assert by_name['sequence_code'].get('is_key') is True
        assert by_name['__from__'].get('on_record') is False
        assert by_name['__from__'].get('in_search') is True
        assert by_name['__to__'].get('in_search') is True
        assert by_name['sequence_code']['label'] == 'Code'
        assert by_name['sequence_code'].get('required') is not True
        assert int(lines[0]['values']['sequence']) == 1
    assert 'align_factory_edit_with_add' not in _TPL


@needs_pack
def test_a_list_is_a_filter_script_and_a_table_script():
    """Same shape as add and edit: no who_field, no role=column."""
    assert 'who_field' not in _SEED
    assert 'when_field' not in _SEED
    assert '<field name="role">column</field>' not in _SEED
    assert 'is_link' not in _SEED
    assert 'job">list-select' not in _SEED
    assert 'job">list-table' not in _SEED
    data = read_seed(_SEED_PATH)
    notice = {
        line['values']['field_name']: line['values']
        for line in lines_of(data, 'notice')
    }
    assert notice['__from__']['label'] == 'From'
    assert notice['__to__']['label'] == 'To'
    assert notice['__from__'].get('on_record') is False
    assert notice['team_id'].get('in_search') is True
    assert notice['team_id'].get('aka') == 'business area'
    assert notice['__from__'].get('reads') == 'create_date'
    assert notice['__from__'].get('aka') == 'created from | since'
    assert notice['__to__'].get('reads') == 'create_date'
    assert notice['__to__'].get('aka') == 'created until | until'
    one = next(t for t in data['templates'] if t['key'] == 'notice')
    assert one['values'].get('heading_search') == 'Filtrar avisos'
    assert one['kind_key'] == 'notice'
    opp_from = {
        line['values']['field_name']: line['values']
        for line in lines_of(data, 'opportunity')
    }
    assert opp_from['__from__'].get('reads') == 'create_date'
    assert opp_from['__to__'].get('reads') == 'create_date'
    leftover = _TPL.split('def move_factory_list_when_to_created')[1].split('\ndef ')[0]
    assert "('reads', '=', 'date_deadline')" in leftover
    assert "{'reads': 'create_date'}" in leftover
    assert 'get_param' not in leftover
    assert 'ICP_LIST_WHEN_CREATED' not in leftover
    assert 'ICP_LIST_WHEN_CREATED' not in _TPL
    assert 'notice-select' in _TPL.split('FACTORY_LIST_SELECT')[1].split(')')[0]
    assert 'opportunity-select' in _TPL.split('FACTORY_LIST_SELECT')[1].split(')')[0]
    tpl_init = _TPL.split('class SecretaryScriptTemplate')[1]
    tpl_init = tpl_init.split('def init(self)')[1].split('\n    def ')[0]
    assert 'stamp_factory_script_names' not in _TPL
    assert 'move_factory_list_when_to_created(' in tpl_init
    assert 'rename_factory_list_keys(' in tpl_init
    assert "_rec_name = 'key'" in _TPL
    joined = _TPL.split('def listing_from_parts')[1].split('\n    def ')[0]
    assert "from ..utils.list_script import EVERYONE, FROM, TO" in joined
    assert "'button': table.heading or ''" in joined
    assert "'ask': select.heading or ''" in joined
    table_seed = _KIND.split('def _seeded_list_table')[1].split('\n    def ')[0]
    assert "'heading': spec.get('button') or ''" in table_seed
    assert "'name':" not in table_seed
    kind = _KIND.split('def listing(self)')[1].split('\n    def ')[0]
    assert 'listing_from_parts(' in kind
    assert 'JOB_LIST_SELECT' in kind
    assert 'JOB_LIST_TABLE' in kind
    assert 'GONE_TEMPLATES' in _TPL
    gone = _TPL.split('GONE_TEMPLATES')[1].split(')')[0]
    assert 'notice-list-select' in gone
    assert 'opportunity-list-select' in gone
    assert "'notice-list'" not in gone
    assert "'opportunity-list'" not in gone
    renamed = _TPL.split('RENAMED_KEYS')[1].split('}')[0]
    assert "'notice-list-table': 'notice-list'" in renamed
    assert "'opportunity-list-table': 'opportunity-list'" in renamed
    reload = _TPL.split('def reload_from_seed')[1].split('\n    def ')[0]
    assert 'rename_factory_list_keys(' in reload
    assert '_reload_seed_file(' in reload
    filed = _TPL.split('def _reload_seed_file')[1].split('\n    def ')[0]
    assert 'RENAMED_KEYS.get' in filed


def test_restore_puts_the_file_back():
    """The button used to ask a hook that invented fields on boot."""
    reload = _TPL.split('def _reload_seed_file')[1].split('\n    def ')[0]
    assert 'read_seed(path)' in reload
    assert "search([('key', '=', spec['key'])]" in reload
    assert 'drop_gone_templates()' in reload
    assert 'fingerprint(' in reload
    assert 'take_published_lines(replace_existing=True)' in reload
    assert '_put_seed_line' in reload
    assert '_write_source' in reload
    assert '_apply_catalog_to_seed' in reload
    assert 'row.line_ids.unlink()' not in reload
    leftovers = reload.split('leftovers = ')[1].split('if leftovers')[0]
    assert 'line.id not in keep_ids' in leftovers
    assert 'not line.provider' not in leftovers
    assert '_put_xmlid' in reload
    write = _TPL.split('def _write_source')[1].split('\n    def ')[0]
    assert 'lang=False' in write
    apply = _TPL.split('def _apply_catalog_to_seed')[1].split('\n    def ')[0]
    assert '_load_module_terms' in apply
    assert '_paint_seed_langs' in apply
    assert 'savepoint()' in apply
    assert 'pns_partner_ext' in apply
    assert 'def _catalog_word' in _TPL
    paint = _TPL.split('def _paint_seed_langs')[1].split('\n    def ')[0]
    assert '_paint_recordset_langs' in paint
    assert '| self.sudo().search' not in paint
    assert 'rows | lines' not in paint
    rows = _TPL.split('def _paint_recordset_langs')[1].split('\n    def ')[0]
    assert '_catalog_word(' in rows
    assert 'if not callable(translate):' not in rows
    take = _TPL.split('def take_published_lines')[1].split('\n    def ')[0]
    assert '_paint_published_langs' in take
    assert '_one_field_one_line' in take
    assert "with_context(lang='en_US')" in take
    pub = _TPL.split('def _paint_published_langs')[1].split('\n    def ')[0]
    assert 'src_row' in pub
    put = _TPL.split('def _put_seed_line')[1].split('\n    def ')[0]
    assert '_record_of_xmlid' in put
    assert 'lang=False' in put
    # The file is the seed. A second list of fields in Python would rot.
    seed_util = (
        _ROOT / 'common' / 'utils' / 'script_seed.py'
    ).read_text(encoding='utf-8')
    assert 'team_id' not in seed_util
    pack_seed()
    assert PACK.name not in _TPL.split('def reload_from_seed')[1].split('\n    def _put_seed_kind')[0]
    data = read_seed(_SEED_PATH)
    notice = next(t for t in data['templates'] if t['key'] == 'notice')
    assert fingerprint(notice, lines_of(data, 'notice'))


def test_an_upgrade_does_not_overwrite_the_seed():
    """Install and Restore write it. A ``-u`` leaves a hand edit alone."""
    put = _TPL.split('def _put_xmlid')[1].split('\n    def ')[0]
    assert "'noupdate': True" in put
    protect = _TPL.split('def protect_seed_xmlids')[1].split('\n\ndef ')[0]
    assert "('model', 'in', list(SEED_MODELS))" in protect
    assert "rows.write({'noupdate': True})" in protect
    for text in (_TPL, _KIND):
        init = text.split('def init(self)')[1].split('\n    def ')[0]
        assert 'protect_seed_xmlids(' in init
    tpl_init = _TPL.split('class SecretaryScriptTemplate')[1]
    tpl_init = tpl_init.split('def init(self)')[1].split('\n    def ')[0]
    assert '_apply_catalog_to_seed' not in tpl_init
    pack_seed()
    root = ET.parse(_SEED_PATH).getroot()
    assert root.tag == 'odoo'
    assert root.get('noupdate') == '1'
