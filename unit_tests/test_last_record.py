# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""«Add that it is on the third floor» is about what was just written."""
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_SESSION = (
    _ROOT / 'common' / 'models' / 'secretary_session.py'
).read_text(encoding='utf-8')
_CTRL = (
    _ROOT / 'common' / 'controllers' / 'secretary.py'
).read_text(encoding='utf-8')
_JS = (
    _ROOT / 'common' / 'static' / 'src' / 'app' / 'js' / 'app.js'
).read_text(encoding='utf-8')


def test_the_thread_remembers_what_it_wrote():
    assert 'last_record = fields.Text(' in _SESSION
    assert 'def remember_record' in _SESSION
    assert 'def last_record_sentence' in _SESSION
    keep = _SESSION.split('def remember_record')[1].split('\n    def ')[0]
    assert 'record_marks.clean_marks' in keep


def test_it_is_written_down_as_soon_as_the_write_lands():
    kept = _CTRL.split('def _keep_what_was_written')[1].split('\n\n\n')[0]
    assert "last.get('model')" in kept
    assert "last.get('name')" in kept
    assert '_keep_what_was_written(rec, out.get(\'records\'))' in _CTRL


def test_the_turn_says_it_and_does_not_filter_by_it():
    """A dataset narrowed to it answers the next question with it."""
    body = _CTRL.split('def _stream_turn_events')[0]
    turn = _CTRL.split('session.forget_marks()')[1].split('trace =')[0]
    assert 'session.last_record_sentence()' in turn
    assert 'message = ' in turn
    # Marks narrow the dataset; this one only ever gets said.
    assert 'narrow_query_data(session.get_last_record' not in _CTRL
    assert body is not None


def test_it_outlives_the_sentence_it_was_written_by():
    """Half a dozen sentences can go into finishing one record."""
    turn = _CTRL.split('session.forget_marks()')[1].split('trace =')[0]
    assert 'forget' not in turn.split('last_record_sentence()')[1]


def test_the_pencil_opens_it_without_it_being_described():
    """The last write is a sentence for the next turn, not a card.

    Choosing Change from the button starts an empty filter. Offering the
    record that was just written made every edit look like the last one.
    """
    found = _JS.split('function findDraft')[1].split('\n    async function findSay')[0]
    assert 'justWritten' not in found
    assert 'openList(kind, { pick: true })' in found
    # The phone is told which model each kind is, and never guesses.
    assert "'model': kind.model_name," in (
        _ROOT / 'common' / 'models' / 'secretary_draft_kind.py'
    ).read_text(encoding='utf-8')


def test_the_phone_keeps_up_without_reloading_the_session():
    note = _JS.split('function noteWritten')[1].split('\n    /**')[0]
    assert 'res.records' in note
    assert 'lastRecord = {' in note
    assert "lastRecord = data.last_record || null;" in _JS
