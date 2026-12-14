# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""The floating button over the dock, and what the plain mode takes away."""
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_APP = _ROOT / 'common' / 'static' / 'src' / 'app'
_JS = (_APP / 'js' / 'app.js').read_text(encoding='utf-8')
_HTML = (_APP / 'index.html').read_text(encoding='utf-8')
_CSS = (_APP / 'css' / 'app.css').read_text(encoding='utf-8')
_UI = (_ROOT / 'common' / 'utils' / 'pwa_ui.py').read_text(encoding='utf-8')
_CTRL_CODE = (_ROOT / 'common' / 'controllers' / 'secretary.py').read_text(encoding='utf-8')


def test_the_button_rides_with_the_dock():
    """Pinned to the screen it drifts the moment the marks bar shows up."""
    dock = _HTML.split('id="dock"')[1].split('</footer>')[0]
    assert 'id="fab"' in dock
    fab = _CSS.split('\n.fab {')[1].split('}')[0]
    assert 'position: absolute' in fab
    assert 'bottom: 100%' in fab


def test_the_column_does_not_steal_taps_from_the_thread():
    fab = _CSS.split('\n.fab {')[1].split('}')[0]
    assert 'pointer-events: none' in fab
    live = _CSS.split('.fab-main,\n.fab-item {')[1].split('}')[0]
    assert 'pointer-events: auto' in live


def test_the_talk_pill_keeps_its_whole_surface():
    """It is pressed and held; a button on top of it would eat the gesture."""
    fab = _CSS.split('\n.fab {')[1].split('}')[0]
    assert 'right: 12px' in fab
    assert 'align-items: flex-end' in fab


def test_the_last_reply_is_not_read_from_under_the_button():
    log = _CSS.split('\n.log {')[1].split('}')[0]
    assert 'padding: 0 0 64px' in log


def test_a_closed_menu_is_out_of_the_way_and_out_of_the_tab_order():
    menu = _CSS.split('.fab-menu {')[1].split('}')[0]
    assert 'visibility: hidden' in menu
    assert '.fab.is-open .fab-menu' in _CSS


def test_what_can_be_started_is_what_this_odoo_can_create():
    """Written into the page, the app offers what may not be there."""
    assert 'data-fab="notice"' not in _HTML
    assert "'new_notice'" not in _UI
    assert 'id="fab-menu" class="fab-menu"></div>' in _HTML
    assert 'id="fab" class="fab"' in _HTML
    assert 'id="fab" class="fab" hidden' not in _HTML
    paint = _JS.split('function paintFab(')[1].split('\n    }')[0]
    assert 'els.fab.hidden = false' in paint
    assert 'draftKinds = data.drafts || []' in _JS
    # And `hidden` has to beat the `display: flex` that lays the column out.
    assert '.fab[hidden] {\n    display: none;\n}' in _CSS


def test_one_green_for_everything_that_starts_something():
    """Three different greens on one screen read as three different apps."""
    assert '--go: #27ae60' in _CSS
    assert '--go-bar: #2ecc71' in _CSS
    for rule in ('\n.fab-main {', '.fab-item {\n    position: absolute'):
        assert 'var(--go)' in _CSS.split(rule)[-1].split('}')[0]
    assert 'background: var(--talk-idle)' in _CSS.split('\n.talk {')[1].split('}')[0]


def test_the_round_one_rests_at_half_over_the_conversation():
    """Solid green it was a wall at the bottom of every screen."""
    assert 'opacity: 0.5' in _CSS.split('\n.fab-main {')[-1].split('}')[0]
    assert 'opacity: 1' in _CSS.split('.fab-main[aria-expanded="true"] {')[1].split('}')[0]


def test_an_open_menu_is_not_half_there():
    """Opened, the options are the screen: faded they read as loading."""
    item = _CSS.split('.fab-item {\n    position: absolute')[1].split('}')[0]
    assert 'opacity: var(--o, 1)' in item
    shut = _CSS.split('.fab-item[data-open="false"] {')[1].split('}')[0]
    assert '--o: 0' in shut


def test_the_one_button_the_app_is_for_is_not_faded():
    """Everything else is an option; this one is the app.

    Half there it read as half disabled, on the one control the thumb goes
    to without looking.
    """
    assert 'opacity: 1' in _CSS.split('\n.talk {')[1].split('}')[0]
    assert 'opacity: 1' in _CSS.split('.talk.is-on {')[1].split('}')[0]
    # Off and busy still say so by going faint.
    assert 'opacity: 0.35' in _CSS.split('.talk.is-off {')[1].split('}')[0]
    off = _CSS.split('.fab-main:disabled {')[1].split('}')[0]
    talk_off = _CSS.split('.talk.is-off {')[1].split('}')[0]
    assert 'background: var(--icon-off)' in off
    assert 'background: var(--icon-off)' in talk_off
    assert 'opacity: 0.35' in off


def test_the_button_does_not_promise_only_new_things():
    """Half of what is in here changes records that already exist.

    A plus on its own said «create». Drawn next to a pencil it says the
    two things the menu does, which is what it is for.
    """
    svg = _HTML.split('id="btn-fab"')[1].split('</button>')[0]
    assert 'x1="6.1" y1="3.5" x2="6.1" y2="10.5"' in svg  # the plus, upright
    assert 'x1="2.6" y1="7" x2="9.6" y2="7"' in svg  # the plus, across
    assert 'M18.6 7.4a2 2 0 1 1 2.7 2.8' in svg  # the pencil, head first
    # Not a page, not a clipboard: those promised one thing or neither.
    assert '<rect' not in svg
    assert 'polyline points="14 3 14 8 19 8"' not in svg


def test_the_drawing_fills_the_circle_it_sits_in():
    """At the size of a bar icon it floated in the middle of the button."""
    svg = _HTML.split('id="btn-fab"')[1].split('</button>')[0]
    assert 'width="30" height="30"' in svg
    # Bigger, not heavier: the same grid and the same stroke.
    assert 'viewBox="0 0 24 24"' in svg
    assert 'stroke-width="2"' in svg


def test_the_drawing_sits_in_the_middle_of_the_circle():
    """A plus and a pencil leave corners a square icon would fill.

    On the grid as drawn they sat up and to the left, and a round button
    shows that straight away. What is centred is what you see.
    """
    svg = _HTML.split('id="btn-fab"')[1].split('</button>')[0]
    # Widest and lowest are the pencil; highest and leftmost are the plus.
    # With the stroke either side, both come out 12 from the middle.
    assert '8.4 20.4' in svg  # the tip, a stroke short of the bottom
    assert 'x1="2.6"' in svg  # the plus, a stroke short of the left
    # And the button centres the drawing itself.
    fab = _CSS.split('\n.fab-main {')[1].split('}')[0]
    assert 'align-items: center' in fab
    assert 'justify-content: center' in fab


def test_the_button_is_named_by_what_it_opens():
    """«Avisos y oportunidades» written out here goes stale on the third.

    The kinds come from the server with their names on them, so the label
    is those names, and a new one says so the day it appears.
    """
    head = _HTML.split('id="btn-fab"')[1].split('>')[0]
    assert 'aria-label' not in head and 'data-ui-aria' not in head
    body = _JS.split('function nameFab')[1].split('\n    }')[0]
    assert 'kind.label' in body
    assert "setAttribute('aria-label'" in body
    # And no leftover wording for it anywhere: nothing says it.
    assert 'new_record' not in _JS
    assert 'New record' not in _UI


def test_the_menu_says_out_loud_whether_it_is_open():
    assert 'aria-expanded="false"' in _HTML.split('id="btn-fab"')[1][:200]
    body = _JS.split('function setFabOpen')[1].split('\n    }')[0]
    assert "setAttribute('aria-expanded'" in body


def test_a_tap_anywhere_else_closes_it():
    outside = _JS.split("on(document, 'click'")[1].split('});')[0]
    assert 'setFabOpen(false)' in outside
    assert 'contains(ev.target)' in outside


def test_without_ai_the_microphone_is_off_but_still_there():
    """Taken off the screen it reads as a broken app instead of a mode."""
    body = _JS.split('function paintTalk')[1].split('\n    }')[0]
    # talkShut() is the gate (plain mode, no card, no note). The class
    # picks the word; the pill does not resize when the mode changes.
    assert 'const off = talkShut();' in body
    assert 'els.talk.disabled = noteRec ? false : (off || working);' in body
    assert "classList.toggle('is-off', off)" in body
    assert '.talk.is-off {' in _CSS
    assert 'data-ui="talk_off_mode"' in _HTML
    assert '.talk.is-off .talk-nope' in _CSS


def test_changing_mode_repaints_the_talk_button():
    body = _JS.split('function paintFlavour')[1].split('\n    }')[0]
    assert 'paintTalk();' in body


def test_script_menus_leave_the_button_before_the_programmed_ones():
    """The menu grows up. The first pill off the button is a script.

    A programmed one with ``before`` asks to lead. The solver paints its
    first label at the top, so the list it receives is this order reversed.
    """
    body = _JS.split('function fabOutward(')[1].split('\n    function ')[0]
    assert 'kind.before' in body
    assert 'lead.concat(scripted).concat(tail)' in body
    assert 'captureFabKind' in body
    assert body.index('captureFabKind') < body.index('toolsKind()')
    assert 'card.offered !== false' in body
    assert 'ticketsKind' not in _JS
    paint = _JS.split('function paintFab(')[1].split('\n    function ')[0]
    assert 'const kinds = fabOutward()' in paint
    assert '.reverse()' not in paint
    assert 'nameFab(kinds)' in paint
    tools = _JS.split('function toolsKind(')[1].split('\n    function ')[0]
    assert 'programmed: true' in tools
    assert 'before:' not in tools
    captured = _JS.split('function captureFabKind(')[1].split('\n    function ')[0]
    assert 'programmed: true' in captured
    assert 'label: card.label' in captured
    jobs = _JS.split('function fabJobs(')[1].split('\n    function ')[0]
    tools_jobs = jobs.split('if (kind.tools)')[1].split('const jobs')[0]
    assert "t('fab_scan'" not in tools_jobs
    assert "t('fab_where'" in tools_jobs
    assert "t('fab_cal'" in tools_jobs
    click = _JS.split("head.className = 'fab-item fab-kind'")[1].split(
        'menu.appendChild(head)',
    )[0]
    assert 'kind.tickets' not in click
    assert 'scanCapture(kind.capture.code)' in click
    assert 'scanTicket' not in _JS


def test_the_card_talk_is_aimed_at_wears_it_on_the_head():
    """An edit stacked on a list would otherwise hide who has the word."""
    body = _JS.split('function paintTalkToken(')[1].split('\n    function ')[0]
    assert "getElementById('draft-card')" in body
    assert "getElementById('list-filter')" in body
    assert 'listDraft' in body
    assert 'has-talk' in body
    assert "mark.className = 'talk-token'" in body
    assert 'card.appendChild(mark)' in body
    assert body.find('appendChild(mark)') < body.find("classList.add('has-talk')")
    assert 'head.insertBefore' not in body
    talk = _JS.split('function paintTalk(')[1].split('\n    function ')[0]
    assert 'paintTalkToken()' in talk
    draft = _JS.split('function paintDraft(')[1].split('\n    function ')[0]
    assert 'paintTalkToken()' in draft
    assert '@keyframes talk-edge' in _CSS
    assert '@keyframes talk-live' in _CSS
    assert 'border-left: 3px solid var(--talk)' in _CSS
    token = _CSS.split('.talk-token {')[1].split('}')[0]
    assert 'right: 8px' in token
    assert 'top: 8px' in token
    assert 'background: var(--talk)' in token
    assert 'var(--go)' not in token
    assert 'animation:' not in token
    beat = _CSS.split(':root {')[1].split('}')[0]
    assert '--talk-beat: 0.75s' in beat
    has = _CSS.split('.log li.has-talk {')[1].split('}')[0]
    assert '--talk-beat:' not in has
    child = _CSS.split('.log li.has-talk .talk-token {')[1].split('}')[0]
    assert 'animation: talk-live var(--talk-beat)' in child
    assert 'function applyTalkBeat(' in _JS
    assert 'branding.talk_beat_seconds' in _JS
    apply = _JS.split('function applyTalkBeat(')[1].split('\n    function ')[0]
    assert "setProperty('--talk-beat'" in apply
    assert '0.75' in apply
    assert "querySelectorAll('.has-talk')" in apply
    load = _JS.split('async function loadBranding(')[1].split(
        '\n    function vapidToBytes(',
    )[0]
    assert 'applyTalkBeat()' in load
    seen = _JS.split("on(document, 'visibilitychange'")[1].split('});')[0]
    assert 'loadBranding()' in seen


def test_the_old_tickets_are_gone_and_accounting_with_them():
    """Billables keeps the tickets. Secretary has no ticket table and needs no accounting."""
    assert not (_ROOT / 'common' / 'models' / 'secretary_ticket.py').exists()
    assert not (_ROOT / 'common' / 'models' / 'account_move.py').exists()
    acl = (_ROOT / 'common' / 'security' / 'ir.model.access.csv').read_text(
        encoding='utf-8',
    )
    assert 'model_secretary_ticket' not in acl
    for stack in ('owl1', 'owl2', 'owl3'):
        manifest = (_ROOT / 'stacks' / stack / 'pns_secretary' / '__manifest__.py').read_text(
            encoding='utf-8',
        )
        assert "'account'" not in manifest
        assert 'secretary_ticket' not in manifest


def test_the_phone_asks_each_kind_whether_it_is_offered():
    load = _JS.split('draftKinds = data.drafts')[1].split('paintFab()')[0]
    assert 'captureKinds = data.captures' in load
    assert 'canTickets' not in _JS
    cards = _CTRL_CODE.split('def _captures_for(')[1].split('\ndef ')[0]
    assert "card['offered'] = bool(model._capture_offered(env.user))" in cards
    assert "'tickets'" not in cards


def test_talk_beat_seconds_accepts_decimals_and_falls_back_to_three_quarters():
    import importlib.util
    path = _ROOT / 'common' / 'utils' / 'talk_beat.py'
    spec = importlib.util.spec_from_file_location('talk_beat', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.DEFAULT_TALK_BEAT == 0.75
    assert mod.talk_beat_seconds(None) == 0.75
    assert mod.talk_beat_from_setting('1.5') == 1.5
    assert mod.talk_beat_from_setting('0,5') == 0.5
    assert mod.talk_beat_from_setting(0) == 0.75
    assert mod.talk_beat_from_setting(-1) == 0.75
    assert mod.talk_beat_from_setting('') == 0.75

    class Params:
        values = {}

        def sudo(self):
            return self

        def get_param(self, key):
            return self.values.get(key, '')

    params = Params()
    env = {'ir.config_parameter': params}
    assert mod.talk_beat_seconds(env) == 0.75
    params.values['pns_secretary.talk_beat_seconds'] = '1.25'
    assert mod.talk_beat_seconds(env) == 1.25
    door = (
        _ROOT / 'common' / 'controllers' / 'secretary.py'
    ).read_text(encoding='utf-8')
    assert "'talk_beat_seconds': self._talk_beat_seconds(env)" in door
    settings = (
        _ROOT / 'common' / 'models' / 'res_config_settings.py'
    ).read_text(encoding='utf-8')
    assert 'secretary_talk_beat_seconds' in settings
    assert 'digits=(16, 2)' in settings
