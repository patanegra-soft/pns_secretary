# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""The badge says which of the two apps this is, and who may change it."""
import importlib.util
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_APP = _ROOT / 'common' / 'static' / 'src' / 'app'
_JS = (_APP / 'js' / 'app.js').read_text(encoding='utf-8')
_HTML = (_APP / 'index.html').read_text(encoding='utf-8')
_CSS = (_APP / 'css' / 'app.css').read_text(encoding='utf-8')
_USERS = (_ROOT / 'common' / 'models' / 'res_users.py').read_text(encoding='utf-8')
_DOOR_PY = _ROOT / 'common' / 'utils' / 'door_user.py'
_CTRL = (
    _ROOT / 'common' / 'controllers' / 'secretary.py'
).read_text(encoding='utf-8')


def _door():
    spec = importlib.util.spec_from_file_location('door_user', _DOOR_PY)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class _User:
    """A user as the door sees it, with only what this asks of it."""

    def __init__(self, mode='ai', admin=True):
        self.name = 'Ana'
        self.email = 'ana@example.com'
        self._mode = mode
        self._admin = admin
        self.written = None

    def _secretary_may_use_ai(self):
        return self._admin

    def secretary_flavour_now(self):
        return self._mode if self._admin else 'plain'


def test_the_door_tells_the_phone_the_mode_and_whether_it_can_change():
    payload = _door().door_user_payload(_User())
    assert payload['flavour'] == 'ai'
    assert payload['ai_allowed'] is True


def test_someone_who_does_not_administer_ai_is_on_the_plain_side():
    """Even with the field saying otherwise: the spending is not theirs."""
    payload = _door().door_user_payload(_User(mode='ai', admin=False))
    assert payload['flavour'] == 'plain'
    assert payload['ai_allowed'] is False


def test_an_older_instance_without_the_field_still_opens_the_door():
    class Bare:
        name = 'Ana'
        email = ''

    assert _door().door_user_payload(Bare()) == {'user_name': 'Ana'}


def test_the_choice_is_kept_on_the_user_not_on_the_phone():
    """Another phone, the same person, the same app."""
    assert "_inherit = 'res.users'" in _USERS
    assert 'secretary_flavour = fields.Selection' in _USERS


def test_the_server_is_the_one_that_says_no():
    """A badge painted by the phone is not a lock."""
    body = _USERS.split('def set_secretary_flavour')[1]
    assert "if flavour == AI and not self._secretary_may_use_ai():" in body
    assert 'group_ai_conversational' in _USERS
    assert 'group_ai_admin' not in _USERS.split('def _secretary_may_use_ai')[1].split('def secretary_flavour_now')[0]


def test_the_tap_asks_the_door_and_repaints_from_the_answer():
    body = _JS.split('async function toggleFlavour')[1].split('\n    }')[0]
    assert "postJson('/secretary/flavour'" in body
    assert 'paintFlavour(res.flavour' in body


def test_a_user_who_cannot_switch_gets_no_tap():
    body = _JS.split('async function toggleFlavour')[1].split('\n    }')[0]
    assert "classList.contains('is-fixed')" in body


def test_the_session_paints_the_badge():
    assert 'applyFlavour(data);' in _JS
    assert 'btn-flavour' in _HTML


def test_the_off_badge_reads_like_the_muted_speaker():
    """Same gesture, same colours: crossed out and in the off tint."""
    off = _CSS.split('.flavour.is-off .ai-badge {')[1].split('}')[0]
    assert 'var(--icon-off)' in off
    slash = _CSS.split('.ai-badge .mute-slash line,')[1].split('}')[0]
    assert '.speak-face .mute-slash line' in _CSS
    assert '#c0392b' in slash
    assert 'stroke-width: 3.25' in slash
    on = _CSS.split('.ai-badge {')[1].split('}')[0]
    assert 'var(--go-bar)' in on
    assert '--ai:' in _CSS.split(':root')[1].split('}')[0]


def test_aut_and_ses_share_the_app_green():
    chip = _CSS.split('\n.menu-chip {')[1].split('}')[0]
    assert 'var(--go-bar)' in chip
    assert 'color: var(--go-bar)' in chip
    assert 'width: max-content' in chip
    assert 'border-radius: 50%' not in chip
    assert '#btn-inbox.menu-chip' not in _CSS
    slot_chip = _CSS.split('.top > .menu-chip {')[1].split('}')[0]
    assert 'width: max-content' in slot_chip
    assert 'min-height: 0' in slot_chip
    sessions = _CSS.split('.float-card .session-list {')[1].split('}')[0]
    assert 'margin-top' in sessions


def test_the_hamburger_is_drawn_so_it_can_be_wider_than_a_letter():
    """As a glyph it came out the size of the text and could not grow."""
    assert 'class="bars"' in _HTML
    bars = _CSS.split('#btn-menu .bars {')[1].split('}')[0]
    assert 'width: 26px' in bars
    assert 'height: 26px' in bars
    assert 'viewBox="0 0 24 24"' in _HTML.split('class="bars"')[1]


def test_the_toolbar_keeps_the_same_gap_between_every_control():
    """Equal columns made Aut / Ses sit on the icons: the chips are wider."""
    bar = _CSS.split('.top {')[1].split('}')[0]
    assert 'justify-content: space-between' in bar
    kids = _CSS.split('.top > .ghost {')[1].split('}')[0]
    assert 'flex: 0 0 auto' in kids
    assert 'class="top-mid"' not in _HTML
    assert 'class="top-slot"' not in _HTML
    assert '.top-mid' not in _CSS
    assert '.top-slot' not in _CSS
    head = _HTML.split('<header class="top">')[1].split('</header>')[0]
    assert 'id="btn-menu"' in head
    assert 'id="btn-flavour"' in head
    assert 'id="btn-inbox"' in head
    assert 'id="btn-session"' in head
    assert 'id="btn-clear"' in head
    assert 'id="btn-speak"' in head
    assert 'id="btn-hard-reset"' in head
    assert head.count('<div') == 0


def test_the_endpoint_answers_with_the_mode_in_force():
    route = _CTRL.split("'/secretary/flavour'")[1].split('@http.route')[0]
    assert 'set_secretary_flavour' in route
    assert "'flavour': now" in route
