# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
import re
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_JS = (_ROOT / 'common' / 'static' / 'src' / 'app' / 'js' / 'app.js').read_text(
    encoding='utf-8',
)
_HTML = (
    _ROOT / 'common' / 'static' / 'src' / 'app' / 'index.html'
).read_text(encoding='utf-8')
_CTRL = (
    _ROOT / 'common' / 'controllers' / 'secretary.py'
).read_text(encoding='utf-8')
_SELF = (
    _ROOT / 'common' / 'ai' / 'contexts' / 'domain' / 'self_secretary'
    / 'self_secretary.xml'
).read_text(encoding='utf-8')
_AGENT = (_ROOT / 'common' / 'models' / 'ai_agent.py').read_text(
    encoding='utf-8',
)


def test_sessions_use_secretary_doors_not_chatboo():
    assert '/secretary/sessions' in _JS
    assert '/secretary/sessions/create' in _JS
    assert '/secretary/sessions/delete' in _JS
    assert '/chatboo/sessions' not in _JS
    assert "showFloat(box, 'sessions')" in _JS
    assert 'id="btn-session"' in _HTML
    assert 'id="btn-session"' in _HTML.split('class="top"')[1].split('</header>')[0]
    assert 'id="replay"' in _HTML.split('id="dock"')[1]
    assert 'action: \'clear\'' in _JS or "action: 'clear'" in _JS
    assert 'window.confirm' not in _JS
    assert "askConfirm(t('clear_confirm'" in _JS
    assert 'localStorage.removeItem(SID)' not in _JS.split(
        'async function clearChat',
    )[1].split('on(els.speak')[0]


def test_pick_opens_only_when_the_turn_sends_labels():
    pick = _JS.split('function showPick')[1].split('function setDrawer')[0]
    assert 'onlyText(item && item.label)' in pick
    assert "showFloat(box, 'pick')" in pick
    assert 'crm.team' not in _JS
    assert 'ba.area' not in _JS
    assert 'crm.team' not in _SELF
    assert 'ba.area' not in _SELF
    copy = _CTRL.split('def _copy_pick')[1].split('def _status_text')[0]
    assert 'item.get(\'label\')' in copy
    assert 'Walkie' not in copy


def test_choosing_marks_the_record_and_asks_the_same_thing_again():
    """"That one" is a record, not a new sentence."""
    pick = _JS.split('function showPick')[1].split('function setDrawer')[0]
    assert 'marks.set(markKey(row.ref.model, row.ref.id), row.ref)' in pick
    assert 'dropMarks();' in pick
    assert 'offerTurn(asked);' in pick
    # A row with no record behind it can only be repeated as words.
    assert 'offerTurn(row.label);' in pick
    assert 'showPick(data.pick || [], data.message)' in _JS
    # An id with no model names nothing.
    copy = _CTRL.split('def _copy_pick')[1].split('def _status_text')[0]
    assert "item.get('model') or item.get('__model')" in copy
    assert "row['model'] = model" in copy


def test_the_top_bar_carries_two_chips_of_three_letters():
    """A phone bar has no room for "Pending authorizations"."""
    css = (
        _ROOT / 'common' / 'static' / 'src' / 'app' / 'css' / 'app.css'
    ).read_text(encoding='utf-8')
    chip = css.split('\n.menu-chip {')[1].split('}')[0]
    assert 'flex: 0 0 auto' in chip
    assert 'border-radius: 999px' in chip
    assert 'data-ui="pending_auth_short"' in _HTML
    paint = _JS.split('function paintSessionName')[1].split('function currentSessionId')[0]
    assert "t('sessions_short', 'Ses')" in paint
    # The name of the session is not lost: it moves to the long label.
    assert "setAttribute('title', full)" in paint
    assert "setAttribute('aria-label', full)" in paint
    ui = (_ROOT / 'common' / 'utils' / 'pwa_ui.py').read_text(encoding='utf-8')
    assert "'pending_auth_short': 'Aut'" in ui
    assert "'sessions_short': 'Ses'" in ui


def test_secretary_soft_pulls_business_area_pack():
    assert '@pns_business_area' in _AGENT
    assert all(
        pack.startswith('pns_')
        for pack in re.findall(r"'@(\w+)'", _AGENT)
    )
    assert 'crm.team' not in _AGENT


def test_user_bubbles_use_chatboo_shape():
    css = (
        _ROOT / 'common' / 'static' / 'src' / 'app' / 'css' / 'app.css'
    ).read_text(encoding='utf-8')
    user = css.split('.log li.user')[1].split('.log li.assistant')[0]
    asst = css.split('.log li.assistant {')[1].split('}')[0]
    assert 'align-self: flex-end' in user
    assert '16px 16px 4px 16px' in user
    assert 'linear-gradient' in user
    assert 'border-left' not in user
    assert 'o_chatboo_user' not in css
    assert 'o_chatboo_message' not in css
    assert 'align-self: flex-start' in asst
    assert '16px 16px 16px 4px' in asst
