# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""A dead line still opens the last door, and a photo waits instead of dying."""
from pathlib import Path

from _android import android, kotlin

_ROOT = Path(__file__).resolve().parents[1]
_JS = (
    _ROOT / 'common' / 'static' / 'src' / 'app' / 'js' / 'app.js'
).read_text(encoding='utf-8')
_SW = (
    _ROOT / 'common' / 'static' / 'src' / 'app' / 'sw.js'
).read_text(encoding='utf-8')
_WATCH = kotlin('TurnWatchService.kt')


def test_a_network_failure_does_not_open_the_key():
    boot = _JS.split('return loadSession()')[1]
    assert "lastDoor.reason === 'network'" in boot
    after = boot.split("reason === 'network'")[1]
    assert after.index('return;') < after.index('showKey()')
    load = _JS.split('async function loadSession')[1].split('async function clearChat')[0]
    assert "reason: 'network'" in load
    assert 'paintPocket(true)' in load
    assert 'rememberSession(data)' in load


def test_the_shell_waits_then_uses_its_copy():
    assert 'function fetchShell' in _SW
    assert 'SHELL_WAIT_MS' not in _SW
    arm = _SW.split('if (liveShell)')[1].split('return;')[0]
    assert 'fetchShell(event.request)' in arm
    shell = _SW.split('function fetchShell')[1].split("addEventListener('fetch'")[0]
    assert "fetch(request, { cache: 'no-store' })" in shell
    assert shell.index("cache: 'no-store'") < shell.index('caches.match')


def test_a_cut_leaves_the_photo_waiting():
    give = _JS.split('function giveUpShot')[1].split('function ensurePile')[0]
    assert "phase = 'waiting'" in give
    assert "phase = 'miss'" in give
    assert give.index("phase = 'waiting'") < give.index("phase = 'miss'")
    assert 'batch_waiting' in _JS
    assert 'batch_not_arrived' in _JS
    assert 'function shellKeepShot' in _JS
    assert 'function resendWaiting' in _JS


def test_the_update_contract_is_the_old_one():
    """Icon colour does not decide whether an update is offered."""
    check = _JS.split('function checkAppUpdate()')[1].split('function shownPwa')[0]
    assert 'phoneDown' not in check
    assert 'linkDown' not in check
    assert 'installApkNow' not in _JS
    assert 'const newer = apkNewer || pageNewer' in check
    offer = _JS.split('function offerAppUpdate')[1].split('function paintWho')[0]
    assert 'bridge.installUpdate()' in offer
    assert "askConfirm(t('update_confirm'" in offer
    assert offer.index('dataset.apk') < offer.index('dataset.page')


def test_no_link_holds_the_ai_badge():
    fn = _JS.split('function flavourNow')[1].split('function paintFlavour')[0]
    assert 'phoneDown()' in fn
    assert "return 'plain'" in fn
    held = _JS.split('function paintFlavourLink')[1].split('function setFabOpen')[0]
    assert "classList.toggle('is-off', true)" in held
    assert "classList.toggle('is-fixed', true)" in held
    assert 'setItem(FLAVOUR' not in held
    back = held.split('paintFlavour(savedFlavour()')[0]
    assert 'savedFlavour()' in held


@android
def test_airplane_mode_is_an_event():
    src = (
        _ROOT / 'android' / 'app' / 'src' / 'main' / 'java'
        / 'com' / 'patanegra' / 'pns_secretary_app' / 'LinkState.kt'
    ).read_text(encoding='utf-8')
    assert 'ACTION_AIRPLANE_MODE_CHANGED' in src
    assert 'registerDefaultNetworkCallback' in src
    lost = src.split('override fun onLost')[1].split('override fun onUnavailable')[0]
    assert 'hasLink(' not in lost
    assert 'publish(false)' in lost
    assert 'RETRY_MS = 3000L' in _WATCH


@android
def test_the_watch_clock_pauses_without_a_link():
    assert 'fun pauseClock' in _WATCH
    assert 'TicketOutbox.drain' in _WATCH
    assert 'LinkState.hasLink' in _WATCH
    # A broken listen still does not become a notification.
    watch = _WATCH.split('if (inFlight)')[1].split('if (draftOpen)')[0]
    assert 'TailResult.Broken -> Thread.sleep' in watch
    assert 'tell(' not in watch.split('TailResult.Broken')[1].split('else ->')[0]
