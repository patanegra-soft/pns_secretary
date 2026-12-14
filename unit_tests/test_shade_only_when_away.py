# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""Android shade only when the Activity is away or the screen is off.

In front with the screen on, the page cue is the only sound. The reply
notification must not post. This file fails the commit if that gate is
removed or bypassed.
"""
from pathlib import Path

from _android import android

_ROOT = Path(__file__).resolve().parents[1]
_KT = (
    _ROOT / 'android' / 'app' / 'src' / 'main' / 'java' / 'com'
    / 'patanegra' / 'pns_secretary_app'
)
_JS = _ROOT / 'common' / 'static' / 'src' / 'app' / 'js' / 'app.js'


@android
def test_notes_tell_is_the_only_reply_notify_and_it_gates():
    notes = (_KT / 'Notes.kt').read_text(encoding='utf-8')
    main = (_KT / 'MainActivity.kt').read_text(encoding='utf-8')
    watch = (_KT / 'TurnWatchService.kt').read_text(encoding='utf-8')
    native = (_KT / 'NativeNotes.kt').read_text(encoding='utf-8')

    assert 'fun shadeFits' in notes
    assert 'activityInFront' in notes
    assert 'isInteractive' in notes
    # Hard stop inside tell — the pocket service cannot race past it.
    tell = notes.split('fun tell(')[1].split('fun keepCue')[0]
    assert 'if (!shadeFits(context)) return' in tell
    assert tell.index('shadeFits') < tell.index('post(')
    # The only notify of the reply id lives in post, and post is private.
    assert 'private fun post(' in notes
    assert 'notify(ID_REPLY' in notes.split('private fun post(')[1]
    assert 'notify(ID_REPLY' not in notes.split('private fun post(')[0]
    # Callers go through tell / tellAway, never post.
    assert 'Notes.post' not in main
    assert 'Notes.post' not in watch
    assert 'Notes.tell' in watch
    assert 'Notes.shadeFits' in main.split('fun tellAway(')[1].split(
        'private val askMicForPage',
    )[0]
    assert 'Notes.activityInFront = true' in main
    assert 'Notes.activityInFront = false' in main
    # onPause alone must not mark away (permission sheet).
    pause = main.split('override fun onPause()')[1].split('override fun onStop()')[0]
    assert 'markAway()' not in pause.split('if (screenOff())')[0]
    # onStop marks away — except while the ticket camera / gallery is open.
    stop = main.split('override fun onStop()')[1].split('private fun screenOff')[0]
    assert 'pickingPhoto()' in stop
    assert 'markAway()' in stop
    assert 'fun pickingPhoto()' in main
    # Page reads the same flag synchronously.
    assert 'fun inFront()' in native
    assert 'Notes.activityInFront' in native.split('fun inFront()')[1].split(
        'fun tell(',
    )[0]


def test_page_asks_native_before_shading_or_ready():
    js = _JS.read_text(encoding='utf-8')
    front = js.split('function appInFront')[1].split('\n    /**')[0]
    assert 'bridge.inFront()' in front
    # Call before the browser fallback reads the mirrored flag.
    assert front.index('bridge.inFront()') < front.index(
        '__secretaryLooking === false',
    )
    pocket = js.split('function tellPocket')[1].split('\n    /**')[0]
    assert 'if (appInFront()) return' in pocket.split('bridge.tell')[0]
    result = js.split('function resultCue')[1].split('function batchHeard')[0]
    assert "playCue('ready'" in result
    assert result.index('appInFront()') < result.index('tellPocket')
