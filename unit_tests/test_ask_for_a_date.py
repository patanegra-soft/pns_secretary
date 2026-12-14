# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""The transcriber that mangles names also mangles numbers: a day is tapped."""
from pathlib import Path
import sys

_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT / 'common'))

from utils.screen_html import screen_html  # noqa: E402

_APP = _ROOT / 'common' / 'static' / 'src' / 'app'
_JS = (_APP / 'js' / 'app.js').read_text(encoding='utf-8')
_CSS = (_APP / 'css' / 'app.css').read_text(encoding='utf-8')
_PACK = (
    _ROOT / 'common' / 'ai' / 'contexts' / 'domain' / 'self_secretary'
    / 'self_secretary.xml'
).read_text(encoding='utf-8')


def test_the_marker_becomes_a_slot_the_page_can_hang_a_picker_on():
    html = screen_html('¿Para qué día? [[date:Fecha prevista]]')
    assert '<span class="ask-date" data-ask="date">Fecha prevista</span>' in html


def test_anything_else_in_square_brackets_is_left_alone():
    assert '[[date:]]' in screen_html('[[date:]]')  # no label, no slot
    assert 'ask-date' not in screen_html('Ver [ficha](https://example.com/x)')
    assert 'ask-date' not in screen_html('Un [aviso] cualquiera')


def test_choosing_a_day_answers_the_question():
    arm = _JS.split('function armDatePickers')[1].split('\n    function ')[0]
    assert ".ask-date[data-ask=\"date\"]" in arm
    assert "field.type = 'date'" in arm
    assert 'offerTurn(field.value)' in arm
    # The day goes as the engine stores days: no 09/22 read as 22 September.
    assert 'toLocale' not in arm
    # A question already answered keeps its answer and stops taking taps.
    assert "document.querySelectorAll('.ask-date-field')" in arm
    assert 'old.disabled = true' in arm
    paint = _JS.split('function paintHtml')[1].split('\n    function ')[0]
    assert 'armDatePickers(el)' in paint
    # Below 16px Android zooms the page the moment the field is tapped.
    assert 'font-size: 16px' in _CSS.split('.ask-date-field')[1]


def test_a_plan_turned_down_for_a_date_is_asked_with_the_picker():
    """The server closes the door; the marker is how the phone opens it."""
    said = _PACK.split('[[date:Label]]')[1]
    assert 'turns your plan down' in said
    assert 'not a sentence asking them to say the day' in said


def test_the_walkie_knows_it_may_ask_and_the_core_prompt_does_not():
    assert '[[date:Label]]' in _PACK
    assert 'one marker per date you need' in _PACK
    # Chatboo has no picker: the marker is Secretary telling its own surface.
    mcp = _ROOT.parent / 'pns_ai_mcp' / 'common' / 'ai' / 'contexts'
    core = mcp / 'system' / 'system_prompt' / 'system_prompt.xml'
    if core.is_file():
        assert '[[date:' not in core.read_text(encoding='utf-8')
