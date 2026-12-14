# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_JS = (_ROOT / 'common' / 'static' / 'src' / 'app' / 'js' / 'app.js').read_text(
    encoding='utf-8',
)
_HTML = (
    _ROOT / 'common' / 'static' / 'src' / 'app' / 'index.html'
).read_text(encoding='utf-8')
_CSS = (
    _ROOT / 'common' / 'static' / 'src' / 'app' / 'css' / 'app.css'
).read_text(encoding='utf-8')
_UI = (_ROOT / 'common' / 'utils' / 'pwa_ui.py').read_text(encoding='utf-8')
_CTRL = (
    _ROOT / 'common' / 'controllers' / 'secretary.py'
).read_text(encoding='utf-8')


def test_talk_is_immediate_only():
    offer = _JS.split('function offerTurn')[1].split('async function sendTurn')[0]
    send = _JS.split('async function attachTurn')[1].split('async function sendTurn')[0]
    assert 'function queueMode' not in _JS
    assert 'function drainQueue' not in _JS
    assert 'function commitTurnMode' not in _JS
    assert 'turnQueue' not in _JS
    assert 'QUEUE_MAX' not in _JS
    assert 'secretary_turn_mode' not in _JS
    assert 'queue_full' not in _JS
    assert 'queue_full' not in _UI
    assert 'mode_queue' not in _UI
    assert 'mode_immediate' not in _UI
    assert 'class="drawer-mode"' not in _HTML
    assert 'name="turn-mode"' not in _HTML
    assert 'value="queue"' not in _HTML
    assert 'turnBusy || turnAbort' in offer
    assert 'turnFlight = sendTurn(payload, replaced);' in offer
    assert 'turnQueue.push' not in offer
    assert 'if (turnBusy || turnAbort) return' in _JS.split(
        'async function sendTurn',
    )[1].split('function muteListen')[0]
    assert 'drainQueue()' not in send
    assert 'turnAbort.abort()' not in send
    assert 'mergePendingCards' in _JS.split('function applyTurnResult')[1].split(
        'async function attachTurn',
    )[0]
    assert 'showVerification' not in _JS
    start = _JS.split('async function startListen')[1].split('function beginPress')[0]
    assert 'isSpeaking()' not in start
    down = _JS.split("on(els.talk, 'pointerdown'")[1]
    assert 'haltSpeech()' in down
    assert 'if (turnBusy || turnAbort) return' in down
    accept = _JS.split('function acceptDrawer')[1].split('function cancelKey')[0]
    assert 'commitSounds()' in accept
    assert 'commitLayout()' in accept
    assert 'savePrefs()' in accept
    assert 'commitTurnMode' not in accept
    assert '.talk.is-busy' in _CSS
    assert "_('The note queue is full. Wait a moment.')" not in _UI
    assert "_('Immediate mode')" not in _UI
    assert "_('Queue mode')" not in _UI


def test_the_inbox_item_is_a_card_without_a_risk_dot():
    """Check, type and the words. No traffic light, no nested bullet."""
    paint = _JS.split('function showInbox')[1].split('\n    function ')[0]
    assert 'planLineText' in paint
    assert "sub.className = 'plan-detail'" not in paint
    clean = _JS.split('function planLineText')[1].split('\n    function ')[0]
    assert "charAt(0) === '·'" in clean
    assert '[🟢🟡🔴]' not in clean
    assert '🟢|🟡|🔴|⚠' in clean
    assert '⚠\\uFE0F?' in clean
    assert '.inbox-item .plan-detail' not in _CSS
    item = _CSS.split('.inbox-item {')[1].split('}')[0]
    assert 'border-radius: 12px' in item
    assert 'border-left: 4px solid var(--accent)' in item
    facts = _CSS.split('.inbox-item ul {')[1].split('}')[0]
    assert 'list-style: none' in facts
    assert 'padding-left: 16px' not in facts


def test_the_inbox_does_not_share_or_copy():
    assert 'function inboxSharePayload' not in _JS
    assert 'function inboxShareText' not in _JS
    paint = _JS.split('function showInbox')[1].split('\n    function ')[0]
    assert 'navigator.share' not in paint
    assert 'function copyPlain' not in _JS
    assert "_('Copy JSON')" not in _UI
    assert 'share' not in paint
    assert "showFloat(box, 'inbox')" in _JS
    assert 'id="btn-inbox"' in _HTML
    assert 'id="btn-inbox"' in _HTML.split('<header class="top">')[1].split('</header>')[0]
    assert 'menu-chip' in _HTML
    assert '.inbox-count' in _CSS
    assert "_('No pending authorizations.')" in _UI
    assert 'Share' not in _HTML
    assert "_('Pending authorizations')" in _UI
    assert "out.get('user_ack_message')" in _CTRL
