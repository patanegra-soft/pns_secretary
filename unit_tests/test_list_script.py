# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""A list is a filter, and accepting it reads rows. Nothing is written."""
from datetime import date

from common.utils import list_script as mod


_SPEC = {
    'who': 'user_id',
    'who_label': 'Comercial',
    'when': 'date_deadline',
    'from_label': 'Fecha desde',
    'to_label': 'Fecha hasta',
    'everyone': ['todos', 'todos los comerciales'],
    'columns': [
        {'field': 'sequence_code', 'label': 'Código', 'link': True},
        {'field': 'name', 'label': 'Descripción'},
    ],
}


def test_it_opens_on_this_user_and_the_last_thirty_days():
    values, labels = mod.defaults(7, 'Ana', date(2026, 9, 22), 'user_id')
    assert values['user_id'] == [7]
    assert values['__from__'] == '2026-08-23'
    assert values['__to__'] == '2026-09-22'
    assert labels['user_id'] == 'Ana'
    assert values['__everyone__'] is False


def test_everyone_drops_the_who_and_a_name_replaces_it():
    values, labels = mod.defaults(7, 'Ana', date(2026, 9, 22), 'user_id')
    values, labels, choices, heard = mod.place(
        _SPEC, values, labels, {'user_id': 'todos'}, lambda name: [],
    )
    assert values['__everyone__'] is True
    assert values['user_id'] == []
    assert labels['user_id'] == 'todos'
    assert heard == ['user_id']
    assert choices == []

    def lookup(name):
        return [{'id': 3, 'name': 'Luis'}] if name == 'Luis' else []

    values, labels, choices, heard = mod.place(
        _SPEC, values, labels, {'user_id': 'Luis'}, lookup,
    )
    assert values['__everyone__'] is False
    assert values['user_id'] == [3]
    assert labels['user_id'] == 'Luis'
    assert 'user_id' in heard


def test_two_names_in_one_sentence_are_the_new_set():
    values, labels = mod.defaults(7, 'Ana', date(2026, 9, 22), 'user_id')

    def lookup(name):
        return [{'id': {'Luis': 3, 'Marta': 4}[name], 'name': name}]

    values, labels, choices, _heard = mod.place(
        _SPEC, values, labels, {'user_id': 'Luis | Marta'}, lookup,
    )
    assert values['user_id'] == [3, 4]
    assert labels['user_id'] == 'Luis, Marta'
    assert choices == []


def test_an_ambiguous_name_is_a_choice_and_does_not_keep_the_default():
    values, labels = mod.defaults(7, 'Ana', date(2026, 9, 22), 'user_id')

    def lookup(name):
        return [{'id': 1, 'name': 'Ana Ruiz'}, {'id': 2, 'name': 'Ana Sol'}]

    values, labels, choices, heard = mod.place(
        _SPEC, values, labels, {'user_id': 'Ana'}, lookup,
    )
    assert values['user_id'] == []
    assert heard == ['user_id']
    assert choices[0]['rows'][0]['name'] == 'Ana Ruiz'
    values, labels = mod.choose(_SPEC, values, labels, {'id': 2, 'name': 'Ana Sol'})
    assert values['user_id'] == [2]
    assert labels['user_id'] == 'Ana Sol'


def test_a_day_moves_and_a_phrase_does_not():
    values, labels = mod.defaults(7, 'Ana', date(2026, 9, 22), 'user_id')
    values, labels, _choices, heard = mod.place(
        _SPEC, values, labels,
        {'__from__': '2026-09-01', '__to__': 'next week'},
        lambda name: [],
    )
    assert values['__from__'] == '2026-09-01'
    assert values['__to__'] == '2026-09-22'
    assert heard == ['__from__']


def test_everyone_is_not_a_filter_and_several_people_are():
    fixed = {'sub_type': 'notice'}
    values, _labels = mod.defaults(7, 'Ana', date(2026, 9, 22), 'user_id')
    own = mod.domain_of(_SPEC, fixed, values)
    assert ('user_id', 'in', [7]) in own
    assert ('date_deadline', '>=', '2026-08-23') in own
    assert ('sub_type', '=', 'notice') in own
    values['__everyone__'] = True
    values['user_id'] = []
    wide = mod.domain_of(_SPEC, fixed, values)
    assert all(item[0] != 'user_id' for item in wide)


def test_a_datetime_day_includes_the_whole_last_day():
    """``<=`` midnight would drop everything created after breakfast."""
    values, _labels = mod.defaults(7, 'Ana', date(2026, 9, 22), 'user_id')
    spec = dict(_SPEC, when='create_date')
    domain = mod.domain_of(spec, {}, values, when_type='datetime')
    assert ('create_date', '>=', '2026-08-23') in domain
    assert ('create_date', '<', '2026-09-23') in domain
    assert ('create_date', '<=', '2026-09-22') not in domain


def test_defaults_are_already_enough_to_accept():
    """Waiting for a spoken sentence hid the note until somebody talked."""
    values, _labels = mod.defaults(7, 'Ana', date(2026, 9, 22), 'user_id')
    assert mod.is_ready(_SPEC, values) is True
    values['__from__'] = ''
    assert mod.is_ready(_SPEC, values) is False
    values, _labels = mod.defaults(7, 'Ana', date(2026, 9, 22), 'user_id')
    values['__everyone__'] = True
    values['user_id'] = []
    assert mod.is_ready(_SPEC, values) is True
    assert mod.is_ready(_SPEC, values, choices=[{}]) is False


def test_a_day_said_as_the_phone_writes_it_is_still_a_day():
    """The card paints 24/08/2026. A model that copies that is not a miss."""
    assert mod.as_iso_day('2026-08-24') == '2026-08-24'
    assert mod.as_iso_day('24/08/2026', ('%d/%m/%Y',)) == '2026-08-24'
    assert mod.as_iso_day('next week') == ''
    assert mod.as_iso_day('next week', ('%d/%m/%Y',)) == ''
    values, labels = mod.defaults(7, 'Ana', date(2026, 9, 22), 'user_id')
    values, labels, _choices, heard = mod.place(
        _SPEC, values, labels,
        {'__from__': '2026-09-01', '__to__': '24/08/2026'},
        lambda name: [],
    )
    assert values['__from__'] == '2026-09-01'
    assert values['__to__'] == '2026-09-22'
    assert heard == ['__from__']


def test_a_pick_list_on_the_filter_is_the_loupe_the_edit_card_uses():
    """Same mark, same rows. The filter used to drop both."""
    spec = {
        'when': 'create_date',
        'filters': [{
            'field': 'team_id', 'label': 'Area', 'type': 'many2one',
            'relation': 'crm.team', 'listable': True,
            'domain': [('active', '=', True)], 'reads': 'name',
        }],
        'columns': [],
    }
    area = next(
        field for field in mod.asked_fields(spec) if field['name'] == 'team_id'
    )
    assert area['listable'] is True
    assert area['domain'] == [('active', '=', True)]
    assert area['reads'] == 'name'
    plain = next(
        field for field in mod.asked_fields({
            'when': 'create_date',
            'filters': [{'field': 'name', 'label': 'Name', 'type': 'char'}],
            'columns': [],
        }) if field['name'] == 'name'
    )
    assert plain['listable'] is False


def test_code_and_area_narrow_the_list_and_are_not_owed():
    spec = {
        'when': 'create_date',
        'from_label': 'From',
        'to_label': 'To',
        'filters': [
            {'field': 'sequence_code', 'label': 'Code', 'type': 'char'},
            {
                'field': 'team_id', 'label': 'Area', 'type': 'many2one',
                'relation': 'crm.team',
            },
        ],
        'columns': _SPEC['columns'],
    }
    names = [field['name'] for field in mod.asked_fields(spec)]
    assert names == ['sequence_code', 'team_id', '__from__', '__to__']
    values, labels = mod.defaults(7, 'Ana', date(2026, 9, 22))
    assert 'user_id' not in values
    assert mod.is_ready(spec, values) is True
    values['sequence_code'] = 'AV/0007'
    values['team_id'] = [4]
    domain = mod.domain_of(spec, {'sub_type': 'notice'}, values, when_type='datetime')
    assert ('sequence_code', 'ilike', 'AV/0007') in domain
    assert ('team_id', 'in', [4]) in domain
    assert ('create_date', '>=', '2026-08-23') in domain
    assert all(item[0] != 'user_id' for item in domain)


def test_the_phone_is_capped_at_a_hundred():
    """Past that the table says so. The number lives here, not in the page."""
    from common.utils.row_limits import DEFAULT_LIST
    assert DEFAULT_LIST == 100


def test_the_code_cell_opens_the_record_in_odoo():
    """The brown mark was for talking about a row. The list only shows it."""
    html = mod.table_html('crm.lead', _SPEC['columns'], [{
        'id': 42,
        'cells': ['AV/0007', 'Avería'],
    }])
    assert 'class="open-odoo"' in html
    assert '/web#id=42' in html
    assert 'model=crm.lead' in html
    assert 'view_type=form' in html
    assert 'AV/0007' in html
    assert 'class="rec"' not in html
    assert '<tr data-id="42">' in html
    assert '<td>Avería</td>' in html
    assert mod.table_html('crm.lead', _SPEC['columns'], []) == ''


def test_picking_is_not_a_filter():
    """Edit-find reuses the same domain. The mark is only how the phone shows it."""
    values, _labels = mod.defaults(7, 'Ana', date(2026, 9, 22), 'user_id')
    values[mod.PICKING] = True
    domain = mod.domain_of(_SPEC, {}, values)
    assert all(item[0] != mod.PICKING for item in domain)
    assert mod.is_picking(values) is True
    assert mod.is_picking({}) is False
    rows = mod.picked_rows([{'id': 42, 'cells': ['AV/0007', 'Avería']}])
    assert rows == [{'id': 42, 'name': 'AV/0007'}]


def test_an_edit_field_is_heard_and_stays_off_the_card_until_said():
    """The salesperson is on the edit script. The list card does not ask it."""
    spec = {
        'when': 'create_date',
        'from_label': 'From',
        'to_label': 'To',
        'filters': [
            {'field': 'team_id', 'label': 'Area', 'type': 'many2one'},
        ],
        'heard': [
            {
                'field': 'user_id', 'label': 'Salesperson', 'type': 'many2one',
                'also': ['seller'], 'relation': 'res.users', 'many': True,
            },
            {
                'field': 'priority', 'label': 'Priority', 'type': 'selection',
                'selection': [('1', 'Low'), ('2', 'High')],
            },
            {'field': 'description', 'label': 'Notes', 'type': 'text'},
        ],
        'columns': _SPEC['columns'],
    }
    asked = [field['name'] for field in mod.asked_fields(spec)]
    assert 'user_id' not in asked
    assert 'priority' not in asked
    heard = [field['name'] for field in mod.heard_fields(spec)]
    assert 'user_id' in heard
    assert 'priority' in heard
    assert 'description' not in heard
    assert mod.hearable('text') is False
    assert mod.hearable('html') is False
    values, labels = mod.defaults(7, 'Ana', date(2026, 9, 22))
    shown = [field['name'] for field in mod.shown_fields(spec, values, labels)]
    assert 'user_id' not in shown
    values, labels, _choices, heard_names = mod.place(
        spec, values, labels, {'priority': 'High', 'user_id': 'Ana'},
        lambda said, field_name=None: [{'id': 7, 'name': 'Ana'}],
    )
    assert values['priority'] == '2'
    assert labels['priority'] == 'High'
    assert values['user_id'] == [7]
    assert 'priority' in heard_names
    shown = [field['name'] for field in mod.shown_fields(spec, values, labels)]
    assert 'priority' in shown
    assert 'user_id' in shown
    domain = mod.domain_of(spec, {}, values, when_type='datetime')
    assert ('priority', '=', '2') in domain
    assert ('user_id', 'in', [7]) in domain
