# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""The app shell learns which turn to listen to from the server.

The number arrives a second or two after the button is released, which is
exactly when Android freezes the page. Read off the page, the shell was
poking a web view that may already be beyond reach, and it said nothing
when it was: leaving on a long turn is the one case this whole service
exists for.
"""
from pathlib import Path

from _android import android, kotlin

_ROOT = Path(__file__).resolve().parents[1]
_SHELL = _ROOT / 'android' / 'app' / 'src' / 'main' / 'java' / 'com' \
    / 'patanegra' / 'pns_secretary_app'
_MAIN = kotlin('MainActivity.kt')
_TAIL = kotlin('TurnTail.kt')
_WATCH = kotlin('TurnWatchService.kt')
_DOOR = (
    _ROOT / 'common' / 'controllers' / 'secretary.py'
).read_text(encoding='utf-8')


def test_the_server_says_which_turn_is_running():
    live = _DOOR.split('def turn_live(')[1].split('\n    @http.route')[0]
    assert "env['secretary.turn.job'].live_for_user(env.user)" in live
    assert "'job_id': live.id if live else 0" in live
    # Somebody else's turn is not this key's turn.
    assert 'env_for_api_key(payload=payload)' in live


@android
def test_the_watch_asks_for_the_number_instead_of_being_handed_it():
    waits = _WATCH.split('private fun waitForNumber(')[1].split('\n    private ')[0]
    assert 'TurnTail.liveJob(origin, apiKey)' in waits
    asks = _TAIL.split('fun liveJob(')[1].split('\n    /**')[0]
    assert 'ask(origin, LIVE_PATH, apiKey)' in asks
    assert 'X-Mcp-Token' in _TAIL.split('private fun ask(')[1]
    # Unreachable is not «no turn»: it tries again until the minute is up.
    assert 'return ""' in asks


@android
def test_nobody_pokes_the_frozen_page_for_it_any_more():
    for gone in ('LateTurn', 'askPageForNumber', 'LATE_TRIES', 'JOB_KEY'):
        assert gone not in _MAIN
        assert gone not in _WATCH


@android
def test_what_is_still_read_off_the_page_is_what_only_it_has():
    """The key, the switch in the drawer, and where the card stood."""
    told = _MAIN.split('private fun tellWhenTurnEnds(')[1].split('\n    /**')[0]
    assert 'readFromPage(\n            API_KEY, BUSY_KEY, CUE_KEY, DRAFT_AT_KEY, DRAFT_OPEN_KEY, CUE_URL_KEY,\n            BATCHES_KEY,\n        )' in told.replace('\r\n', '\n') or (
        'BATCHES_KEY' in told and 'CUE_URL_KEY' in told
    )
    assert 'CUE_URL_KEY = "secretary_sound_note_url"' in _MAIN
    assert 'Notes.keepCue' in told


@android
def test_a_service_is_not_held_up_when_nothing_is_on_the_way():
    """Written the moment the button is released, so it is always there."""
    told = _MAIN.split('private fun tellWhenTurnEnds(')[1].split('\n    /**')[0]
    assert 'if (!flying && !script && batches.isEmpty())' in told
    assert 'return@readFromPage' in told.split('if (!flying && !script && batches.isEmpty())')[1]
    assert "const val BUSY_KEY = \"secretary_turn_busy\"" in _MAIN


@android
def test_every_turn_leaves_the_busy_mark():
    """A tap is the same job as the button. Without the mark the pocket is deaf."""
    app = (
        _ROOT / 'common' / 'static' / 'src' / 'app' / 'js' / 'app.js'
    ).read_text(encoding='utf-8')
    offer = app.split('function offerTurn(')[1].split('async function replaceTurn(')[0]
    assert 'markTurnOpen()' in offer
    assert offer.index('markTurnOpen()') < offer.index('sendTurn(payload, replaced)')
    attach = app.split('async function attachTurn(')[1].split('async function sendTurn(')[0]
    assert 'markTurnOpen()' in attach
    assert 'if (finished) markTurnClosed()' in attach
    send = app.split('async function sendTurn(')[1].split('\n    function muteListen(')[0]
    assert 'markTurnOpen()' in send
    ended = _WATCH.split('is TailResult.Ended')[1].split('TailResult.Broken')[0]
    assert 'tell(' in ended
    assert 'R.string.reply_ready' in ended
    assert 'Notes.replyReady(' not in ended


@android
def test_the_server_words_a_silent_turn():
    """New wording reaches the pocket without a new APK; the compiled one is the floor."""
    ctrl = (
        _ROOT / 'common' / 'controllers' / 'secretary.py'
    ).read_text(encoding='utf-8')
    tail = ctrl.split('def turn_tail(')[1].split('@http.route')[0]
    assert "_code(_phone_env(env), 'Reply ready.')" in tail
    terminal = ctrl.split('def _terminal(')[1].split('def generate()')[0]
    assert terminal.count("'ready': ready") == 2
    shell = (
        _ROOT / 'android' / 'app' / 'src' / 'main' / 'java' / 'com' / 'patanegra'
        / 'pns_secretary_app' / 'TurnTail.kt'
    ).read_text(encoding='utf-8')
    assert 'optString("ready")' in shell.split('fun readyIn(')[1]
    ended = _WATCH.split('is TailResult.Ended')[1].split('TailResult.Broken')[0]
    assert 'result.ready.ifEmpty { getString(R.string.reply_ready) }' in ended


@android
def test_the_webview_does_not_keep_the_drawer_html():
    """The version line is in the index. A cached copy never had it."""
    setup = _MAIN.split('fun configureWebView')[1].split('fun attachSpeech')[0]
    assert 'LOAD_NO_CACHE' in setup
    assert 'LOAD_DEFAULT' not in setup
    assert 'APP_VERSION_JS' in _MAIN
    assert '__secretaryAppVersion' in _MAIN
    assert 'BuildConfig.VERSION_NAME' in _MAIN
    assert 'START_JS = STANDALONE_JS + APP_VERSION_JS + LOOKING_JS + SPEECH_JS + HUSH_JS' in _MAIN


@android
def test_a_ticket_pile_is_watched_from_the_pocket():
    """The page cannot reach the server with the screen off. The shell can."""
    told = _MAIN.split('private fun tellWhenTurnEnds(')[1].split('\n    /**')[0]
    assert 'BATCHES_KEY' in told
    assert 'secretary_batches_live' in _MAIN
    assert 'watchBatches(' in _WATCH
    assert 'TurnTail.batchState' in _WATCH
    # The kind says its words; an old server that does not is a ticket one.
    assert 'ready.ifEmpty { getString(R.string.tickets_ready) }' in _WATCH
    assert 'optJSONObject("capture")?.optString("ready")' in _TAIL
    # A pile already finished when the screen goes off must not ring again.
    watch = _WATCH.split('private fun watchBatches(')[1].split('private fun tell(')[0]
    assert 'var sawWork = false' in watch
    assert 'if (live && sawWork)' in watch
    assert 'BATCH_PATH = "/secretary/batch/status"' in _TAIL
    app = (
        _ROOT / 'common' / 'static' / 'src' / 'app' / 'js' / 'app.js'
    ).read_text(encoding='utf-8')
    assert "const BATCHES = 'secretary_batches_live'" in app
    assert 'function stampLiveBatches' in app
    assert 'function pileStillReading' in app
    stamp = app.split('function stampLiveBatches')[1].split('function watchBatch')[0]
    assert 'batchWatch' not in stamp
    assert "hasNativeShell() ? 'peek' : 'watch'" in app
    assert 'if (!appInFront()) return' in app.split('function watchBatch(')[1].split('function refreshBatches')[0]


def test_leaving_while_the_photos_go_up_still_rings():
    """Back pressed with photos on their way, or just landed.

    The list the shell reads on the way out was empty in both cases, so
    nobody watched the pile and the cue waited for the app to come back.
    """
    app = (
        _ROOT / 'common' / 'static' / 'src' / 'app' / 'js' / 'app.js'
    ).read_text(encoding='utf-8')
    still = app.split('function pileStillReading')[1].split('function stampLiveBatches')[0]
    assert 'if (localStill(li)) return true;' in still
    sent = app.split('function sendShot(')[1].split('function postShot(')[0]
    assert sent.index('armPileRead(li);') < sent.index('stampLiveBatches();')
    landed = app.split('function postShot(')[1].split('async function addBatchPhotos')[0]
    assert landed.index('paintBatchLine(tr, added.line);') < landed.index('stampLiveBatches();')

