# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""Export and Import are the same document, and a hole is not a stop."""
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT / 'common'))

from utils.script_backup import (  # noqa: E402
    compact,
    kind_values,
    kinds_from_payload,
    line_values,
    lines_of,
    script_head,
    scripts_from_payload,
    spoken_map,
    unheard,
)


def test_unknown_keys_are_left_on_the_floor():
    """A field this instance has never heard of does not fail the file."""
    row = {
        'key': 'notice-add',
        'job': 'add',
        'kind_key': 'notice',
        'encabezado': 'should not crash',
        'lines': [
            {'field_name': 'name', 'label': 'Name', 'invented': True},
            {'label': 'no field, dropped'},
            'not a dict',
        ],
    }
    head = script_head(row)
    assert head['key'] == 'notice-add'
    assert 'encabezado' not in head
    kept = lines_of(row)
    assert [line['field_name'] for line in kept] == ['name']
    assert 'invented' not in kept[0]


def test_what_is_left_out_is_said():
    line = {'field_name': 'name', 'invented': True, 'langs': {}}
    script = {
        'key': 'notice-add', 'job': 'add', 'kind_key': 'notice',
        'encabezado': 'x', 'langs': {},
        'lines': [line, dict(line), {'label': 'no field'}, 'not a dict'],
    }
    kind = {'key': 'notice', 'model_name': 'crm.lead', 'colour': 'blue'}
    payload = {
        'what': 'secretary.script.template', 'version': 2, 'extra': 1,
        'kinds': [kind, {'key': 'no-model'}],
        'scripts': [script, {'heading': 'no key'}, {'key': 'no-job', 'odd': 1}],
    }
    strange, broken = unheard(payload)
    assert strange == {
        ('file', 'extra'): 1,
        ('kinds', 'colour'): 1,
        ('scripts', 'encabezado'): 1,
        ('scripts', 'odd'): 1,
        ('lines', 'invented'): 2,
    }
    assert broken == {'kinds': 1, 'scripts': 1, 'lines': 2}
    # A list, and one script alone, are read the same way.
    for shape in ([script], script):
        strange, broken = unheard(shape)
        assert strange == {('scripts', 'encabezado'): 1, ('lines', 'invented'): 2}
        assert broken == {'lines': 2}


def test_every_field_the_export_writes_is_known():
    """A backup of today says nothing when it comes back."""
    import re

    def keys(path, start, end):
        source = (_ROOT / 'common' / 'models' / path).read_text(encoding='utf-8')
        return set(re.findall(r"^\s+'(\w+)': ", source.split(start)[1].split(end)[0], re.M))

    models = 'secretary_script_template.py'
    line = dict.fromkeys(keys(models, 'one = compact({', '})'), 'x')
    script = dict(dict.fromkeys(keys(models, 'out = compact({', '})'), 'x'), lines=[line])
    kind = dict.fromkeys(keys('secretary_draft_kind.py', 'out = compact({', '})'), 'x')
    assert line and kind and len(script) > 1
    payload = {'what': 'secretary.script.template', 'kinds': [kind], 'scripts': [script]}
    assert unheard(payload) == ({}, {})


def test_a_missing_optional_field_is_empty_not_an_error():
    line = line_values({'field_name': 'priority'})
    assert line['aka'] is False
    assert line['default_value'] is False
    assert line['role'] == 'ask'
    assert line_values({'field_name': '  '}) is None
    assert line_values(None) is None


def test_the_wrapped_file_a_list_and_a_single_script_are_the_same():
    one = {'key': 'notice-add', 'job': 'add', 'lines': []}
    assert [row['key'] for row in scripts_from_payload({'scripts': [one]})] == [
        'notice-add',
    ]
    assert [row['key'] for row in scripts_from_payload([one])] == ['notice-add']
    assert [row['key'] for row in scripts_from_payload(one)] == ['notice-add']
    assert scripts_from_payload({'what': 'other'}) == []
    assert scripts_from_payload(None) == []


def test_kinds_come_back_with_the_scripts():
    payload = {
        'kinds': [
            {'key': 'notice', 'model_name': 'crm.lead', 'name': 'Notice'},
            {'key': 'no-model'},
            {'garbage': True},
        ],
        'scripts': [],
    }
    kinds = kinds_from_payload(payload)
    assert [row['key'] for row in kinds] == ['notice']
    assert kind_values({'key': 'x'}) is None


def test_a_row_without_a_job_is_not_a_script():
    assert script_head({'key': 'x'}) is None
    assert script_head({'key': 'x', 'job': ''}) is None
    assert script_head({'key': 'x', 'job': 'add'})['job'] == 'add'


def test_an_old_file_name_on_the_script_is_left_on_the_floor():
    """The form title used to be a third copy of key. Import must not write it."""
    head = script_head({
        'key': 'notice-add',
        'job': 'add',
        'name': 'Create notice',
        'heading': 'New notice',
    })
    assert 'name' not in head
    assert head['heading'] == 'New notice'


def test_the_job_in_the_file_is_the_job():
    """Import does not keep a list of verbs. Eight out, eight in."""
    backup = (
        _ROOT / 'common' / 'utils' / 'script_backup.py'
    ).read_text(encoding='utf-8')
    assert 'JOBS' not in backup
    assert 'ROLES' not in backup
    assert script_head({'key': 'notice-select', 'job': 'list-select'})[
        'job'
    ] == 'list-select'
    assert script_head({'key': 'notice-list', 'job': 'list-table'})[
        'job'
    ] == 'list-table'
    assert script_head({'key': 'notice-list-table', 'job': 'list-table'})[
        'job'
    ] == 'list-table'
    assert script_head({'key': 'notice-list', 'job': 'list'})['job'] == 'list'
    payload = {
        'scripts': [
            {'key': 'notice-add', 'job': 'add'},
            {'key': 'notice-edit', 'job': 'edit'},
            {'key': 'notice-list-select', 'job': 'list-select'},
            {'key': 'notice-list-table', 'job': 'list-table'},
            {'key': 'opportunity-add', 'job': 'add'},
            {'key': 'opportunity-edit', 'job': 'edit'},
            {'key': 'opportunity-list-select', 'job': 'list-select'},
            {'key': 'opportunity-list-table', 'job': 'list-table'},
        ],
    }
    rows = scripts_from_payload(payload)
    heads = [script_head(row) for row in rows]
    assert len(heads) == 8
    assert all(head is not None for head in heads)


def test_the_role_in_the_file_is_the_role():
    """A list column stays a column. Remapping it to ask would lose the grid."""
    assert line_values({'field_name': 'name', 'role': 'column'})['role'] == (
        'column'
    )
    assert line_values({'field_name': 'name', 'role': 'ask'})['role'] == 'ask'


def test_empty_text_stays_out_false_stays_in():
    """Blank boxes are not configuration. Inactive is."""
    row = compact({
        'key': 'notice-add',
        'job': 'add',
        'who_field': '',
        'active': False,
        'seeded': True,
        'lines': [{
            'field_name': 'name',
            'label': 'Name',
            'aka': '',
            'required': True,
            'is_link': False,
        }],
    })
    assert 'who_field' not in row
    assert row['active'] is False
    assert row['seeded'] is True
    assert row['lines'][0]['required'] is True
    assert row['lines'][0]['is_link'] is False
    assert 'aka' not in row['lines'][0]


def test_the_number_is_the_place_in_the_list():
    """A repeated number is not an order. The file list is.

    Two lines that both say 10 stay in the order they were written, and
    come back as 1 and 2. A later line with a smaller number moves up.
    """
    tied = lines_of({
        'lines': [
            {'field_name': 'description', 'sequence': 10},
            {'field_name': 'name', 'sequence': 10},
            {'field_name': 'partner_id', 'sequence': 20},
        ],
    })
    assert [line['field_name'] for line in tied] == [
        'description', 'name', 'partner_id',
    ]
    assert [line['sequence'] for line in tied] == [1, 2, 3]
    moved = lines_of({
        'lines': [
            {'field_name': 'name', 'sequence': 30},
            {'field_name': 'partner_id', 'sequence': 10},
        ],
    })
    assert [line['field_name'] for line in moved] == ['partner_id', 'name']
    assert [line['sequence'] for line in moved] == [1, 2]


def test_other_languages_ride_with_the_row():
    """An old file has no langs. A new one keeps them, off the columns."""
    assert spoken_map({'heading': 'New notice'}) == {}
    spoken = spoken_map({
        'langs': {
            'es_ES': {'label': 'Cliente', 'aka': 'empresa | contacto'},
            'xx': {'label': ''},
            '': {'label': 'no'},
        },
    })
    assert spoken == {
        'es_ES': {'label': 'Cliente', 'aka': 'empresa | contacto'},
    }
    lines = lines_of({
        'lines': [{
            'field_name': 'partner_id',
            'label': 'Customer',
            'langs': {'es_ES': {'label': 'Cliente'}},
        }],
    })
    assert lines[0]['label'] == 'Customer'
    assert lines[0]['langs']['es_ES']['label'] == 'Cliente'
    assert 'langs' not in line_values({
        'field_name': 'partner_id',
        'langs': {'es_ES': {'label': 'Cliente'}},
    })
