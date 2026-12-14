# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""A line note is transcribed on its own, not as the next line of the thread.

Given the thread's last lines as hints, the speech model wrote them into
the note as if they had been said.
"""
from pathlib import Path

_JS = (Path(__file__).resolve().parents[1] / 'common' / 'static' / 'src'
       / 'app' / 'js' / 'app.js').read_text(encoding='utf-8')


def _fn(name):
    return _JS.split('async function %s(' % name)[1].split('\n    }\n')[0]


def test_the_note_goes_up_without_the_thread():
    assert 'transcribeBlob(blob, { alone: true })' in _fn('finishLineNote')
    body = _fn('transcribeBlob')
    assert 'session_id: alone ? null : (currentSessionId() || null)' in body
    assert 'hints: alone ? [] : markedLabels()' in body


def test_a_talk_turn_still_carries_the_thread():
    assert 'await transcribeBlob(blob);' in _fn('afterRecord')
