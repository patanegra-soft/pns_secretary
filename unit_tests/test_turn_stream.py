# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_CTRL = (_ROOT / 'common' / 'controllers' / 'secretary.py').read_text(
    encoding='utf-8',
)
_JS = (_ROOT / 'common' / 'static' / 'src' / 'app' / 'js' / 'app.js').read_text(
    encoding='utf-8',
)
_CSS = (_ROOT / 'common' / 'static' / 'src' / 'app' / 'css' / 'app.css').read_text(
    encoding='utf-8',
)
_UI = (_ROOT / 'common' / 'utils' / 'pwa_ui.py').read_text(encoding='utf-8')
_JOB = (
    _ROOT / 'common' / 'models' / 'secretary_turn_job.py'
).read_text(encoding='utf-8')
_SW = (_ROOT / 'common' / 'static' / 'src' / 'app' / 'sw.js').read_text(
    encoding='utf-8',
)
_HTML = (
    _ROOT / 'common' / 'static' / 'src' / 'app' / 'index.html'
).read_text(encoding='utf-8')


def test_turn_streams_engine_status_not_a_closed_json():
    assert 'def _iter_turn' in _CTRL
    assert 'def _status_text' in _CTRL
    assert 'def _sse_event' in _CTRL
    assert "mimetype='text/event-stream'" in _CTRL
    assert 'direct_passthrough=True' in _CTRL
    assert 'X-Accel-Buffering' in _CTRL
    assert "ev == 'status'" in _CTRL
    assert "_sse_event('status'" in _CTRL
    assert '_drain_engine' not in _CTRL
    turn = _CTRL.split('def turn(')[1].split('def turn_tail')[0]
    assert 'Job.enqueue' in turn
    assert 'job.spawn()' in turn
    assert '_iter_turn(' not in turn
    assert 'def generate()' not in turn
    assert '_tail_job' not in turn
    assert "'job_id': job.id" in turn
    assert 'registry.cursor' in _CTRL.split('def _tail_job')[1]
    tail = _CTRL.split('def _tail_job')[1].split('def _job_for_user')[0]
    assert 'request.env' not in tail
    assert 'pending_json, pick_json, script_json, error, prompt' in tail
    assert 'def _terminal' in tail


def test_status_line_is_only_the_engine_message():
    status = _CTRL.split('def _status_text')[1].split('def _sse_event')[0]
    assert "('message', 'label')" in status
    assert 'content' not in status
    assert 'Thinking' not in status
    assert '||' not in status
    wait = _JS.split('async function attachTurn')[1].split('async function sendTurn')[0]
    assert 'evt.message || evt.label' in wait
    assert "if (msg) setWaitStatus" in wait
    assert "|| 'Working'" not in _JS
    assert '|| "Working"' not in _JS
    assert "|| 'Pensando'" not in _JS


def test_wait_row_shows_status_and_cancel():
    assert 'function cancelTurn' in _JS
    assert 'function abortTurnNow' in _JS
    assert 'function hideFloat' in _JS
    assert 'function showFloat' in _JS
    assert 'function setWaitStatus' in _JS
    assert 'function parseSseBlock' in _JS
    assert 'function readSse' in _JS
    assert 'new AbortController' in _JS
    assert 'wait-label' in _JS
    assert 'wait-cancel' in _JS
    assert "t('thinking', 'Thinking…')" in _JS
    assert "t('generation_cancelled', 'Generation cancelled.')" in _JS
    assert "t('cancel', 'Cancel')" in _JS
    assert "t('cancel_generation', 'Cancel generation?')" in _JS
    assert "t('yes_cancel', 'Yes, cancel')" in _JS
    assert "t('keep_waiting', 'Keep waiting')" in _JS
    cancel = _JS.split('function cancelTurn')[1].split('function setWaitStatus')[0]
    assert 'abortTurnNow()' in cancel
    assert '/secretary/turn/cancel' in cancel
    assert "showFloat(card, 'cancel')" in cancel
    assert cancel.index("t('yes_cancel'") < cancel.index('abortTurnNow')
    assert '_("Thinking…")' in _UI or "_('Thinking…')" in _UI
    assert "_('Generation cancelled.')" in _UI
    assert "_('Cancel generation?')" in _UI
    assert 'wait-row' in _CSS
    assert 'wait-label' in _CSS
    assert 'wait-cancel' in _CSS
    assert '.float-layer' in _CSS


def test_hide_overlay_is_gone():
    assert 'function hideAway' not in _JS
    assert 'function showAway' not in _JS
    assert 'id="btn-away"' not in _HTML
    assert 'wait-hide' not in _JS
    assert '.wait-hide' not in _CSS
    assert '#app-shell.is-away' not in _CSS
    assert "_('Hide')" not in _UI
    assert "_('Show')" not in _UI


def test_turn_job_lives_outside_the_request():
    assert '_name = \'secretary.turn.job\'' in _JOB
    assert 'chatboo.async.request' not in _JOB
    assert 'chatboo.session' not in _JOB
    assert 'def enqueue' in _JOB
    assert 'def spawn' in _JOB
    assert 'def _process' in _JOB
    assert 'def request_cancel' in _JOB
    assert 'append_user' in (
        _ROOT / 'common' / 'models' / 'secretary_session.py'
    ).read_text(encoding='utf-8')
    assert '/secretary/turn/tail' in _CTRL
    assert '/secretary/turn/cancel' in _CTRL
    assert '/secretary/push/subscribe' in _CTRL
    assert 'vapid_public' in _CTRL
    assert 'function attachTurn' in _JS
    assert 'function settleWaitBubble' in _JS
    assert 'job_done' in _JS
    assert "payload['job_done']" in _CTRL
    read = _JS.split('async function readSse')[1].split('function addWaitBubble')[0]
    assert 'if (buf)' in read
    attach = _JS.split('async function attachTurn')[1].split('async function sendTurn')[0]
    assert 'if (!finished)' in attach
    assert 'settleWaitBubble' in attach
    assert '/secretary/turn/tail' in _JS
    assert 'function subscribePush' in _JS
    assert 'function armPush' in _JS
    assert 'function persistJob' in _JS
    assert 'function forgetJob' in _JS
    assert 'function noteJobAway' in _JS
    assert 'function watchJob' in _JS
    assert 'function noteJobShade' not in _JS
    assert 'function clearJobShade' not in _JS
    assert 'function tellSw' in _JS
    assert "on(window, 'pagehide', noteJobAway)" in _JS
    assert 'noteJobAway()' in _JS.split("on(document, 'visibilitychange'")[1]
    assert 'armPush()' in _JS.split('async function sendTurn')[1].split('function muteListen')[0]
    watch = _JS.split('function watchJob')[1].split('function noteJobAway')[0]
    assert 'job-watch' in watch
    assert 'Thinking' not in watch
    tell = _JS.split('function tellSw')[1].split('function watchJob')[0]
    assert 'showNotification' not in tell
    assert 'watchJob()' in _JS.split('async function sendTurn')[1].split('function muteListen')[0]
    send = _JS.split('async function sendTurn')[1].split('function muteListen')[0]
    assert '/secretary/turn/tail' in send
    assert "fetch('/secretary/turn'" in send
    assert 'userCancel = true' in _JS.split('function abortTurnNow')[1].split('function cancelTurn')[0]
    assert 'setAppBadge' in _JS
    assert 'addEventListener(\'push\'' in _SW or 'addEventListener("push"' in _SW
    # The cache name is filled in when the worker is served, from the
    # walkie files. The Odoo module version is not that name.
    assert 'secretary-shell-v{{shell_version}}' in _SW
    assert 'SHELL_VERSION_MARK' in (
        _ROOT / 'common' / 'controllers' / 'secretary.py'
    ).read_text(encoding='utf-8')
    ctrl = (
        _ROOT / 'common' / 'controllers' / 'secretary.py'
    ).read_text(encoding='utf-8')
    assert 'pwa_cache_token(brand)' in ctrl
    assert "source.replace(SHELL_VERSION_MARK, pwa_cache_token(brand))" in ctrl
    assert 'job-clear' in _SW
    assert "body = 'Reply ready.'" not in _SW
    assert "title = 'Secretary'" not in _SW.split('function showJobNote')[1].split('function noteIfAway')[0]
    assert 'function showJobNote' in _SW
    assert 'function hasForegroundClient' in _SW
    assert 'function noteIfAway' in _SW
    assert 'function watchJob' in _SW
    assert 'job-watch' in _SW
    assert 'job-away' not in _SW
    assert 'Thinking' not in _SW
    assert 'addEventListener(\'message\'' in _SW or 'addEventListener("message"' in _SW
    assert 'secretary-job-' in _SW
    assert 'renotify: true' in _SW
    assert 'silent: true' in _SW
    assert "type: 'play-note'" in _SW
    shown = _SW.split('function showJobNote')[1].split('function noteIfAway')[0]
    assert 'sound: sound' in shown
    process = _JOB.split('def _process')[1].split('def _cancel_flag')[0]
    assert '_iter_turn' in process
    assert "state='cancelled'" in process
    finish = _JOB.split('def _finish_row')[1].split('def _start_heartbeat')[0]
    assert 'append_assistant' in finish
    assert "state == 'done'" in finish
    notify = _JOB.split('def _notify_phone')[1]
    assert "'job_id': self.id" in notify
    assert "'sound': sound" in notify
    assert 'no push subscription' in notify
    wp = (_ROOT / 'common' / 'utils' / 'web_push.py').read_text(encoding='utf-8')
    send = wp.split('def send_web_push')[1].split('def _send_with_cryptography')[0]
    assert '_vapid_sub' in wp
    assert 'mailto:secretary@localhost' not in wp
    assert '_send_with_cryptography' in send
    cek = wp.split('key_prk = HKDF')[1].split('nonce = HKDF')[0]
    assert 'length=16' in cek
    assert 'length=32' not in cek
    assert "rec._notify_phone()" in _JOB.split('def reclaim_stale')[1].split('def live_for_user')[0]


def test_cancel_does_not_speak_or_persist():
    attach = _JS.split('async function attachTurn')[1].split(
        'async function sendTurn',
    )[0]
    abort = attach.split("err.name === 'AbortError'")[1]
    assert 'userCancel' in abort.split('} else')[0]
    assert 'speak(' not in abort.split('fillBubble')[1].split('} else')[0]
    assert 'playCue' not in abort
    cancelled = _JOB.split("state='cancelled'")[0].split('if self._cancel_flag')[-1]
    assert 'append_assistant' not in cancelled
