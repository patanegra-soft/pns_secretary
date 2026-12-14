# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""Fields nothing demands, and which ones the record cannot be born without."""
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_KIND = (
    _ROOT / 'common' / 'models' / 'secretary_draft_kind.py'
).read_text(encoding='utf-8')
_SCRIPT = (
    _ROOT / 'common' / 'utils' / 'draft_script.py'
).read_text(encoding='utf-8')
_JS = (
    _ROOT / 'common' / 'static' / 'src' / 'app' / 'js' / 'app.js'
).read_text(encoding='utf-8')
_CSS = (
    _ROOT / 'common' / 'static' / 'src' / 'app' / 'css' / 'app.css'
).read_text(encoding='utf-8')


def test_a_kind_can_offer_what_nothing_asks_for():
    """Worth saying is a line like any other, with the owed box unticked."""
    template = (
        _ROOT / 'common' / 'models' / 'secretary_script_template.py'
    ).read_text(encoding='utf-8')
    assert 'required = fields.Boolean(' in template
    # And the seed knows which is which when it writes the create script.
    assert "for name in said.get('more') or []:" in _KIND
    assert 'required=False' in _KIND


def test_they_are_on_the_script_from_the_start_not_only_when_editing():
    """Collected while somebody is talking beats typed in afterwards."""
    body = _SCRIPT.split('def script_for')[1].split('\n\ndef ')[0]
    # One list, in the order its lines are in. Which job it is belongs to
    # the kind: a blank one and an existing one are two scripts.
    assert 'kind.script_of(record)' in body
    seed = _KIND.split('def _seeded_add')[1].split('\n    def ')[0]
    assert 'fields_wanted' in seed
    assert "required_fields.FROM_FORM" in seed


def test_nothing_offered_is_ever_owed():
    """The script closes whether or not they were said."""
    body = _SCRIPT.split('def _asked_of')[1].split('\n\ndef ')[0]
    assert 'engine.FROM_MODEL if line.required else engine.FROM_FORM' in body
    assert "'required': bool(line.required)" in body
    owed = _SCRIPT.split('def still_missing')[1].split('\n\ndef ')[0]
    assert "field['source'] == FROM_FORM" in owed
    assert "field.get('locked')" in owed
    assert 'continue' in owed


def test_the_script_says_which_ones_it_cannot_do_without():
    """Filled in, an owed field stopped looking any different."""
    row = _JS.split('function draftRow')[1].split('\n    function ')[0]
    assert "field.required" in row
    assert "field.source === 'form' ? '' : ' is-owed'" not in row
    mark = _CSS.split('.draft-field.is-owed .draft-name::after {')[1].split('}')[0]
    assert 'content: "*"' in mark
