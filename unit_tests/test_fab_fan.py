# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""The floating button, in two levels and two layouts.

Six flat buttons grew with every kind: a third one would have made nine.
Two levels stop that arithmetic. Which of the two shapes a person gets
is theirs, and what travels is the key, never the word on screen.

The geometry is the design solver. This file only checks the phone uses
it, and that fan and list stay the same two levels.
"""
import re
import sys
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT / 'common'))

from utils.fab_layout import (  # noqa: E402
    DEFAULT_LAYOUT,
    LAYOUTS,
    layout_keys,
    normalize_layout,
)

_APP = _ROOT / 'common' / 'static' / 'src' / 'app'
_JS = (_APP / 'js' / 'app.js').read_text(encoding='utf-8')
_LAYOUT = (_APP / 'js' / 'fab-menu-layout.js').read_text(encoding='utf-8')
_DESIGN_PATH = _ROOT / 'docs' / 'design' / 'pwa' / 'fab-menu-layout.js'
_CSS = (_APP / 'css' / 'app.css').read_text(encoding='utf-8')
_DOOR = (
    _ROOT / 'common' / 'controllers' / 'secretary.py'
).read_text(encoding='utf-8')
_USERS = (
    _ROOT / 'common' / 'models' / 'res_users.py'
).read_text(encoding='utf-8')
_SETTINGS = (
    _ROOT / 'common' / 'models' / 'res_config_settings.py'
).read_text(encoding='utf-8')
_HTML = (_APP / 'index.html').read_text(encoding='utf-8')


def _design():
    """The design solver. Notes stay in this repo; the published tree has none."""
    if not _DESIGN_PATH.is_file():
        pytest.skip('The design notes are not published')
    return _DESIGN_PATH.read_text(encoding='utf-8')


def test_what_is_stored_is_the_key_and_never_the_word():
    """Improve the Spanish and the app must not notice."""
    assert layout_keys() == ('fan', 'flat')
    assert normalize_layout('fan') == 'fan'
    assert normalize_layout('flat') == 'flat'
    assert normalize_layout('abanico') == DEFAULT_LAYOUT
    assert normalize_layout('') == DEFAULT_LAYOUT
    assert normalize_layout(None) == DEFAULT_LAYOUT
    assert DEFAULT_LAYOUT == 'flat'
    assert 'list(LAYOUTS)' in _USERS
    assert 'secretary_fab_layout = fields.Selection' in _USERS
    assert 'secretary_fab_layout' not in _SETTINGS
    assert dict(LAYOUTS)['flat'] == 'Plain list'
    assert "card.fab_layout === 'fan' ? 'fan' : 'flat'" in _JS
    assert 'name="fab-layout"' in _HTML
    assert 'class="drawer-layout"' in _HTML
    assert '<select id="fab-layout"' in _HTML
    assert 'type="radio"' not in _HTML
    assert 'reinstall-hint' not in _HTML
    assert 'id="btn-change-pin"' in _HTML


def test_it_arrives_as_data_so_nothing_has_to_be_reinstalled():
    """A new asset version is for a cached icon; this is not one."""
    assert 'door_user_payload(env.user)' in _DOOR
    assert 'secretary_prefs_now' in _USERS
    assert 'set_secretary_prefs' in _USERS
    assert 'write_layout' not in _SETTINGS
    assert 'secretary_fab_layout' not in _SETTINGS


def test_the_phone_ships_the_same_geometry():
    """Rewriting the solver in the app is how the last fan ate the thread."""
    _DESIGN = _design()
    for name in (
        'solveFan', 'solveList', 'solveMenu', 'fanRect',
        'applyItem', 'measure', 'tipCentre', 'listSolo',
    ):
        assert 'function %s' % name in _DESIGN
        assert 'function %s' % name in _LAYOUT
    assert 'axis: 337.5' in _DESIGN and 'axis: 337.5' in _LAYOUT
    assert 'phiMax: 75' in _DESIGN and 'phiMax: 75' in _LAYOUT
    assert 'soloBearing: 315' in _LAYOUT
    assert 'listOverlap: 0.5' in _LAYOUT
    # The walkie cannot import a module. The wrap does not touch the math.
    assert 'global.FabMenuLayout' in _LAYOUT
    assert "layout: fabLayout === 'flat' ? 'list' : 'fan'" in _JS
    assert 'Fab.solveMenu(' in _JS
    assert 'Fab.applyItem(' in _JS
    assert 'Fab.measure(' in _JS


def test_the_setting_moves_the_words_and_nothing_else():
    """Two structures would have been two sets of bugs to find."""
    paint = _JS.split('function paintFab(')[1].split('\n    function ')[0]
    assert 'fabShown = kinds.filter' in paint
    assert 'layoutFab()' in paint
    assert 'paintFlatMenu' not in _JS
    assert 'paintFanMenu' not in _JS
    assert 'function fanTurn(' not in _JS
    assert 'function reachFor(' not in _JS


def test_a_kind_is_a_word_and_never_a_drawing():
    """A picture of a notice is this app deciding what one looks like."""
    paint = _JS.split('function paintFab(')[1].split('\n    function ')[0]
    assert 'head.textContent = kind.label' in paint
    assert "head.className = 'fab-item fab-kind'" in paint
    assert 'icon' not in paint.split("head.textContent = kind.label")[0]
    jobs = _JS.split('function fillFabJobs(')[1].split('\n    function ')[0]
    assert 'mark.innerHTML = job.icon' in jobs
    assert 'word.textContent = job.word' in jobs
    assert 'CARET_ICON' not in _JS


def test_the_menu_offers_create_and_list_from_the_scripts():
    """Change left the menu. The pencil on the card is what edits."""
    jobs = _JS.split('function fabJobs(')[1].split('\n    function ')[0]
    assert 'kind.make !== false' in jobs
    assert 'kind.list' in jobs
    assert 'kind.edit' not in jobs
    assert 'openDraft(kind.key)' in jobs
    assert 'findDraft(kind)' not in jobs
    assert 'openList(kind)' in jobs
    paint = _JS.split('function paintFab(')[1].split('\n    function ')[0]
    assert 'return fabJobs(kind).length;' in paint


def test_opening_a_kind_takes_the_other_kinds_away():
    """Three more words with nowhere to put them is what broke the last try."""
    paint = _JS.split('function paintFab(')[1].split('\n    function ')[0]
    assert 'fabSel === index ? null : index' in paint
    place = _JS.split('function layoutFab(')[1].split('\n    function ')[0]
    assert 'fabSel == null || fabSel === i' in place
    close = _JS.split('function setFabOpen(')[1].split('\n    function ')[0]
    assert 'fabSel = null' in close
    assert 'dropFabJobsSoon()' in close


def test_closing_the_round_one_closes_the_level_under_it():
    """Reopened, it would show a kind chosen a conversation ago."""
    body = _JS.split('function setFabOpen(')[1].split('\n    function ')[0]
    assert 'fabSel = null' in body
    assert 'layoutFab()' in body


def test_the_fan_does_not_stand_a_word_on_its_end():
    """75° is the cap. Vertical was how List ate the document."""
    assert 'phiMax: 75' in _LAYOUT
    assert re.search(r'270 \+ cfg\.phiMax', _LAYOUT)


def test_siblings_share_one_reach():
    """A private r per card is how they stacked on the thread."""
    assert 'common ring' in _LAYOUT
    assert 'r += 1' in _LAYOUT
    assert '--fab-reach' not in _JS
    assert '--fab-turn' not in _JS
    assert '--fab-reach' not in _CSS


def test_the_chosen_kind_turns_to_the_solo_bearing():
    """Leaving it where it was left no room for its three."""
    assert 'soloBearing: 315' in _LAYOUT
    assert 'same r, rotate to 315' in _LAYOUT


def test_the_list_parks_the_chosen_kind_on_the_nearest_slot():
    """Same idea as 315°: one left, in the hole closest to the mother."""
    _DESIGN = _design()
    assert 'function listSolo' in _LAYOUT
    assert 'function listSolo' in _DESIGN
    assert 'closest to the mother' in _LAYOUT
    assert 'closest to the mother' in _DESIGN
    assert 'L2.rects[L2.rects.length - 1]' in _LAYOUT
    assert 'L2.rects[L2.rects.length - 1]' in _DESIGN
    # Same reading order as Crear / Modificar / Listar: first kind on top.
    assert 'solveList(fabRect, kindLs, Z, { topDown: true }' in _LAYOUT
    assert 'solveList(fabRect, kindLs, Z, { topDown: true }' in _DESIGN


def test_level_three_starts_on_its_parent():
    """Created already open they popped in from nowhere.

    And with the transition still on, the first --x/--y write flew them
    from 0,0 — the top of the layer — instead of from the mother.
    """
    place = _JS.split('function layoutFab(')[1].split('\n    function ')[0]
    assert 'fabJobsFresh' in _JS
    assert 'offsetWidth' in place
    assert 'applyItem(el, jobRect(i), false' in place
    assert "el.style.transition = 'none'" in place
    assert "el.style.transition = ''" in place
    assert 'jobPivot' in place
    assert 'dropFabJobsSoon' in _JS
    fill = _JS.split('function fillFabJobs(')[1].split('\n    function ')[0]
    assert "item.dataset.open = 'false'" in fill


def test_the_list_steps_on_half_the_parent():
    place = _JS.split('function layoutFab(')[1].split('\n    function ')[0]
    assert "'list'" in place
    assert 'listOverlap: 0.5' in _LAYOUT


def test_pills_are_siblings_on_the_layer():
    """Nested arms with a local transform was how the last fan flew."""
    assert 'fab-arm' not in _JS
    assert 'fab-sub' not in _JS
    assert '.fab-arm' not in _CSS
    menu = _CSS.split('.fab-menu {')[1].split('}')[0]
    assert 'position: fixed' in menu
    assert 'inset: 0' in menu
    item = _CSS.split('.fab-item {\n    position: absolute')[1].split('}')[0]
    assert 'translate3d(var(--x), var(--y), 0)' in item
    assert 'rotate(var(--a))' in item


def test_a_closed_pill_is_out_of_the_way():
    shut = _CSS.split('.fab-item[data-open="false"] {')[1].split('}')[0]
    assert '--o: 0' in shut
    assert 'pointer-events: none' in shut


def test_overflow_is_said_not_invented_around():
    place = _JS.split('function layoutFab(')[1].split('\n    function ')[0]
    assert "console.warn('secretary fab overflow'" in place
    assert 'ok === false' in place


def test_the_door_serves_the_solver():
    assert '/secretary/fab-menu-layout.js' in _HTML
    assert _HTML.index('fab-menu-layout.js') < _HTML.index('/secretary/app.js')
    assert 'def secretary_fab_layout_js' in _DOOR
    sw = (_APP / 'sw.js').read_text(encoding='utf-8')
    assert '/secretary/fab-menu-layout.js' in sw


def test_one_green_because_the_corner_already_says_the_level():
    """Two colours saying the same thing read as two different apps."""
    assert 'fab-dot' not in _JS and 'fab-dot' not in _CSS
    assert 'fab-word' not in _JS and 'fab-word' not in _CSS
    assert '\n.fab-kind {' not in _CSS
    assert 'var(--brand)' not in _CSS.split('.fab-menu {')[1]
    item = _CSS.split('.fab-item {\n    position: absolute')[1].split('}')[0]
    assert 'background: var(--go)' in item
