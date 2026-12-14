# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""Dictating is not something you stand still for.

A script is filled in over minutes, out of a pocket, between a phone call
and a photo. Android freezes the app on every one of those, and a request
in the air when it does is a request that dies. What it did is written
down where it is worked out, so a dead request is not a lost sentence: the
question on the way back is not «did it work» but «how is it».
"""
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_JS = (
    _ROOT / 'common' / 'static' / 'src' / 'app' / 'js' / 'app.js'
).read_text(encoding='utf-8')
_DOOR = (
    _ROOT / 'common' / 'controllers' / 'secretary.py'
).read_text(encoding='utf-8')


def _fn(name):
    return _JS.split('function %s(' % name)[1].split('\n    /**')[0]


def test_what_the_sentence_did_is_written_before_it_is_answered():
    said = _DOOR.split('def draft_say(')[1].split('\n    @http.route')[0]
    kept = said.split('draft.keep(')[1]
    assert 'values=values, labels=labels, choices=choices' in kept
    # The answer is what it holds now, not what the sentence was.
    assert said.rindex('draft.keep(') < said.rindex('return _json(')


def test_a_request_that_died_does_not_read_as_an_answer():
    """«I could not place that» about a sentence that was never heard."""
    sends = _fn('draftSends')
    broke = sends.split('} catch (e) {')[1].split('}')[0]
    assert 'return' in broke
    assert 'draftStopped' not in broke


def test_coming_back_reads_it_instead_of_saying_it_again():
    back = _JS.split("on(document, 'visibilitychange'")[1].split('});')[0]
    assert 'refreshDraft()' in back
    assert 'nudgeDraft' not in _JS


def test_an_answer_that_arrives_late_lands_on_the_card_it_left():
    """Another script by then is another record; do not write on it."""
    sends = _fn('draftSends')
    assert 'const id = draft && draft.id;' in sends
    assert 'if (!draft || draft.id !== id) return;' in sends


def test_a_card_that_did_not_move_is_not_read_out_again():
    """Put the phone away, take it out: nothing happened, say nothing."""
    shown = _fn('showDraft')
    assert 'draftMark(draft) === draftMark(fresh)' in shown
    mark = _fn('draftMark')
    for part in ('d.values', 'd.labels', 'd.choices', 'd.missing',
                 'd.touched', 'd.card'):
        assert part in mark


def test_the_plan_waiting_is_on_the_card_and_not_in_the_tab():
    made = _DOOR.split('def draft_create(')[1].split('\n    @http.route')[0]
    assert "draft.keep(verification_id=" in made
    shown = _fn('showDraft')
    assert 'sent: !!state.verification_id' in shown


def test_a_recording_that_never_arrived_is_not_a_refusal():
    """Nothing said it failed, so it read as nothing having been said."""
    got = _JS.split('async function transcribeBlob(')[1].split('\n    }')[0]
    assert 'err.answered = true' in got
    after = _JS.split('async function afterRecord(')[1].split('\n    /**')[0]
    assert 'if (!(err && err.answered))' in after
    assert 'heldAudio = blob' in after


def test_the_recording_goes_up_again_from_the_front():
    again = _fn('nudgeAudio')
    assert 'afterRecord(blob, listenGen)' in again
    assert 'heldAudio = null' in again
    back = _JS.split("on(document, 'visibilitychange'")[1].split('});')[0]
    assert 'nudgeAudio()' in back
