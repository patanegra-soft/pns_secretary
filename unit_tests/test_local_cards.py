# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""Ticket cards keep a screen copy and do not treat a download as an edit."""
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_JS = (
    _ROOT / 'common' / 'static' / 'src' / 'app' / 'js' / 'app.js'
).read_text(encoding='utf-8')


def test_the_screen_copy_lives_outside_the_update_cache():
    assert "indexedDB.open('secretary_cards'" in _JS
    assert 'const SCREEN_SIDE = 1280' in _JS
    assert 'function keepScreen' in _JS
    assert 'function screenPhoto' in _JS
    update = _JS.split('async function updateApp')[1].split('function takeInstallEvent')[0]
    assert 'unregister' not in update
    assert 'caches.delete' in update


def test_a_refresh_does_not_clear_the_sent_mark():
    paint = _JS.split('function paintBatchLine')[1].split('function openFaceShot')[0]
    assert 'sentDirty' not in paint
    assert 'sentSig' not in paint
    assert 'A refresh, including the first download' in paint


def test_a_change_after_the_send_is_pending_again():
    """The last send does not cover a sheet or a pin that arrives later."""
    pin = _JS.split('function pinWhenKnown')[1].split('function openHere')[0]
    assert 'rowLocked(tr)' in pin
    assert pin.index("data.status !== 'ok'") < pin.index('markPileDirty(li)')
    shown = _JS.split('function applyBatch')[1].split('function seatPairs')[0]
    assert 'watch && hadRows && !known' in shown
    assert 'markPileDirty(li)' in shown
    assert "li.dataset.sentDirty !== '1'" in shown
    assert 'watch && pileGrew(li)' in shown
    grew = _JS.split('function pileGrew')[1].split('function alreadySent')[0]
    assert 'dataset.sentSig' in grew
    assert 'dataset.line' in grew
    assert 'sent = []' not in grew
    assert 'function sentSigRows' in _JS
    sent = _JS.split('li.dataset.sentSig = sig')[1].split('function shareBatch')[0]
    assert 'pileGrew(li)' in sent
    paint = _JS.split('function paintBatchLine')[1].split('function openFaceShot')[0]
    assert 'markPileDirty' not in paint
    assert 'function forgetLine' in _JS
    assert "who !== 'local'" in shown
    assert 'forgetLine(id)' in shown


def test_opening_a_sent_card_does_not_treat_the_download_as_a_new_reading():
    """The first status after a reload is sync. It must not wipe the send mark."""
    grew = _JS.split('function pileGrew')[1].split('function alreadySent')[0]
    assert 'return false' in grew.split('sentSigRows')[1]
    restore = _JS.split('function restoreBatch')[1].split('function hasNativeShell')[0]
    assert restore.index('loadPile') < restore.index('watchBatch')
    assert restore.rindex('watchBatch') > restore.rindex('.then')
    shown = _JS.split('function applyBatch')[1].split('function seatPairs')[0]
    assert 'sentSigRows(incoming)' in shown
    assert 'who !== \'local\' && pileGrew' not in shown


def test_an_already_sent_card_is_not_sent_again():
    send = _JS.split('async function sendBatch')[1].split('function release')[0]
    assert 'alreadySent(li)' in send
    assert send.index('alreadySent(li)') < send.index("dataset.delivering = '1'")
