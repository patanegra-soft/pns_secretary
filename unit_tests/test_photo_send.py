# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""A photo send has a clock, one attempt, and does not call the pile finished early."""
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_MODEL = (
    _ROOT / 'common' / 'models' / 'secretary_scan_batch.py'
).read_text(encoding='utf-8')
_CTRL = (
    _ROOT / 'common' / 'controllers' / 'secretary.py'
).read_text(encoding='utf-8')
_JS = (
    _ROOT / 'common' / 'static' / 'src' / 'app' / 'js' / 'app.js'
).read_text(encoding='utf-8')


def test_the_same_attempt_is_the_same_row():
    add = _MODEL.split('def add_line')[1].split('def pin_later')[0]
    assert '_line_for_attempt' in add
    assert 'attempt_batch_uniq' in _MODEL
    assert 'unique(batch_id, attempt)' in _MODEL
    assert '_attempt_of' in _CTRL
    assert 'batch.add_line(shot, _place_of(payload), _attempt_of(payload))' in _CTRL


def test_the_answer_is_saved_on_a_fresh_cursor():
    drain = _MODEL.split('def _drain')[1].split('def _forget_lines')[0]
    assert '_save_fresh' in drain
    assert 'timedelta(seconds=180)' in drain
    fresh = _MODEL.split('def _save_fresh')[1].split('def _save_read')[0]
    assert 'registry_of(dbname).cursor()' in fresh
    close = _MODEL.split('def _close_stuck_reads')[1].split('def phone_payload')[0]
    bury = _MODEL.split('def _bury_reads')[1].split('def _close_stuck_reads')[0]
    assert 'self.id in _BATCH_THREADS' in close
    assert 'if self.id in _BATCH_THREADS:\n            return' not in close
    assert 'self._bury_reads(stuck)' in close
    assert 'The reading could not be saved.' in bury
    assert 'read_token' in bury
    again = _JS.split('function rowAgain')[1].split('function markedAgain')[0]
    assert "dataset.read === 'queued'" not in again
    assert "dataset.read === 'running'" not in again
    assert 'self._close_stuck_reads()' in _MODEL.split('def phone_payload')[1].split(
        'def _ensure_where',
    )[0]


def test_ready_waits_for_a_photo_that_has_not_landed():
    apply = _JS.split('function applyBatch')[1].split('function seatPairs')[0]
    assert 'localStill(li)' in apply
    assert 'anyMiss(li)' in apply
    send = _JS.split('function sendShot')[1].split('async function addBatchPhotos')[0]
    assert 'const SEND_MS = 90000' in _JS
    assert 'attempt: shot.attempt' in send
    assert 'batch_sending' in _JS
    assert 'batch_not_arrived' in _JS
    assert 'batch_cancel_send' in _JS
    assert 'batch-act-retry' not in _JS
    assert 'function rowAgain' in _JS
    assert "phase === 'miss'" in _JS.split('function rereadMarked')[1].split('function dropMarked')[0]
    assert 'function wantThumb' in _JS
    assert "dataset.delivering = '1'" in _JS
    locked = _JS.split('async function sendBatch')[1].split('function release')[0]
    assert "playCue('up')" in locked
    assert locked.index("dataset.delivering = '1'") < locked.index("playCue('up')")
    assert 'TURN_CW' in _JS and 'TURN_CCW' in _JS
    assert 'is-ccw' in _JS
    assert '(clockwise ? 1 : -1) * Math.PI / 2' in _JS
    start = _JS.split('async function startBatch')[1].split('function shrinkPhoto')[0]
    assert "paintBatch('', files.length, code)" in start
    assert 'function ensurePile' in _JS
    assert "dataset.phase = 'sending'" in start


def test_a_photo_that_lands_is_a_pending_change():
    """A picture accepted after Odoo was already sent blinks again."""
    shot = _JS.split('function postShot')[1].split('function resendWaiting')[0]
    assert shot.index('added.line') < shot.index('markPileDirty(li)')
    paint = _JS.split('function paintBatchLine')[1].split('function openFaceShot')[0]
    assert 'sentDirty' not in paint


def test_a_camera_photo_is_not_dropped_for_size():
    """The reader needs the camera file. It shrinks when the bill is posted."""
    turn = _CTRL.split('def _photo_of')[1].split('def _attempt_of')[0]
    assert "startswith('data:image/')" in turn
    assert '6000000' not in turn
    assert 'len(shot)' not in turn
