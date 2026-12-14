# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_SESS = (_ROOT / 'common' / 'models' / 'secretary_session.py').read_text(
    encoding='utf-8',
)
_CTRL = (_ROOT / 'common' / 'controllers' / 'secretary.py').read_text(
    encoding='utf-8',
)
_JS = (
    _ROOT / 'common' / 'static' / 'src' / 'app' / 'js' / 'app.js'
).read_text(encoding='utf-8')
_CSS = (
    _ROOT / 'common' / 'static' / 'src' / 'app' / 'css' / 'app.css'
).read_text(encoding='utf-8')
_HTML = (
    _ROOT / 'common' / 'static' / 'src' / 'app' / 'index.html'
).read_text(encoding='utf-8')


def test_thread_keeps_the_marked_records():
    assert 'marked_refs' in _SESS
    assert 'def remember_marks' in _SESS
    assert 'def marked_labels' in _SESS
    assert 'def narrow_query_data' in _SESS
    # What a mark is and what it narrows lives in the engine, shared with
    # the other clients that let you point at a row.
    assert 'from odoo.addons.pns_ai_mcp.utils import record_marks' in _SESS
    assert 'record_marks.clean_marks(refs)' in _SESS
    assert 'record_marks.narrow_rows(self.get_marks(), rows)' in _SESS


def test_marks_narrow_the_dataset_and_feed_the_transcriber():
    turn = _CTRL.split('def turn(')[1].split('def turn_tail')[0]
    assert "rec.remember_marks(payload.get('refs'))" in turn
    assert 'narrow_query_data(session.get_fresh_query_data())' in _CTRL
    hints = _CTRL.split('def _speech_hints')[1].split('def _stream_turn')[0]
    assert 'session.marked_labels()' in hints


def test_the_transcriber_gets_no_sentence_from_the_thread():
    """A chat transcriber copied the last answer into the next clip."""
    hints = _CTRL.split('def _speech_hints')[1].split('def _stream_turn')[0]
    assert 'get_message_list' not in hints
    assert 'recent_speech' not in hints
    assert 'def recent_speech' not in _SESS


def test_the_transcriber_gets_the_names_just_shown():
    """Rows on screen are what the user names next: their labels go in."""
    hints = _CTRL.split('def _speech_hints')[1].split('def _stream_turn')[0]
    assert 'session.shown_labels()' in hints
    assert 'len(label) <= _HINT_CHARS' in hints
    shown = _SESS.split('def shown_labels')[1].split('\n    def ')[0]
    assert 'row_label_for_record' in shown
    assert "row.get('__model')" in shown


def test_the_tap_is_said_to_the_engine_not_only_filtered():
    """A shrunken dataset is silent: the model just searched the name again."""
    assert 'def marks_sentence' in _SESS
    said = _SESS.split('def marks_sentence')[1].split('\n    def ')[0]
    assert 'record_marks.marks_sentence(self.get_marks())' in said
    it = _CTRL.split('def _iter_turn')[1].split('\ndef ')[0]
    assert 'session.marks_sentence()' in it
    assert "message = '%s\\n\\n%s' % (message, marked)" in it


def test_a_row_tap_is_the_brown_mark_not_a_subject():
    """The pencil and a tap remember one row. They do not start a batch."""
    assert 'function armMarks' not in _JS
    assert 'can-mark' not in _JS
    assert 'is-marked' not in _JS
    assert 'id="marks-bar"' not in _HTML
    spot = _JS.split('function spotRow')[1].split('\n    function ')[0]
    assert "querySelectorAll('.log tr.is-spot')" in spot
    assert 'is-spot' in _CSS
    assert 'is-marked' not in _CSS
    assert 'can-mark' not in _CSS
    armed = _JS.split('function armListEdit')[1].split('\n    function ')[0]
    assert 'spotRow(row)' in armed
    assert 'spotRow(row, true)' in armed
    face = _JS.split('function showBatchFace')[1].split('\n    function ')[0]
    assert 'spotRow(tr)' in face
    # A second tap on the open row folds it; that is the toggle, not spotRow(tr, true).
    assert 'foldBatchFace(li, tr)' in face
    assert 'tr.classList.contains(\'is-spot\')' in face or "tr.classList.contains('is-spot')" in face
    fold = _JS.split('function foldBatchFace')[1].split('\n    function ')[0]
    assert 'box.hidden = true' in fold
