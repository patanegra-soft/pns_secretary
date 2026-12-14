# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""The other wait, the one that had nobody speaking for it.

Without the agent the button fills fields on a card, and the sentence still
goes to a provider to be broken up before it lands anywhere. Same minute of
waiting, no turn to listen to: the phone went in a pocket and said nothing,
and a long dictation ended with the user finding out at the bottom of it
that one field had been owed the whole time.
"""
from pathlib import Path

from _android import android, kotlin

_ROOT = Path(__file__).resolve().parents[1]
_APP = (
    _ROOT / 'common' / 'static' / 'src' / 'app' / 'js' / 'app.js'
).read_text(encoding='utf-8')
_DRAFT = (
    _ROOT / 'common' / 'models' / 'secretary_draft.py'
).read_text(encoding='utf-8')
_DOOR = (
    _ROOT / 'common' / 'controllers' / 'secretary.py'
).read_text(encoding='utf-8')
_SHELL = _ROOT / 'android' / 'app' / 'src' / 'main' / 'java' / 'com' \
    / 'patanegra' / 'pns_secretary_app'
_MAIN = kotlin('MainActivity.kt')
_TAIL = kotlin('TurnTail.kt')
_WATCH = kotlin('TurnWatchService.kt')
_NOTES = kotlin('Notes.kt')


def test_the_mark_stays_on_through_the_slow_half():
    """It was dropped the moment before the wait it was there to cover."""
    after = _APP.split('async function afterRecord(')[1].split('\n    async ')[0]
    placing = after.split('if (text && draft) {')[1].split('} else if')[0]
    assert 'markTurnClosed()' not in placing
    assert 'draftSay(text)' in placing


def test_it_goes_off_when_the_sentence_lands_here_instead():
    """The turn mark drops. The card stays open, which is the other cue."""
    sends = _APP.split('async function draftSends(')[1].split('\n    /**')[0]
    assert sends.index('markTurnClosed()') < sends.index('stampDraft(data.at)')
    assert 'markDraftShut' not in sends
    # Died with the request: left on, so the shell speaks for it.
    lost = sends.split('} catch (e) {')[1].split('}')[0]
    assert 'markTurnClosed' not in lost


def test_a_card_put_away_leaves_nothing_running():
    for closes in ('function closeDraft(', 'function releaseDraft('):
        body = _APP.split(closes)[1].split('\n    /**')[0]
        assert "stampDraft('')" in body
        assert 'markDraftShut()' in body
        assert 'markTurnClosed()' in body


def test_coming_back_to_it_stands_the_watch_down():
    """Read on screen, a mark left on sends a service off after nothing."""
    look = _APP.split('async function refreshDraft(')[1].split('\n    /**')[0]
    assert '!(draft && draft.busy)' in look
    assert 'markTurnClosed()' in look


def test_when_the_card_last_moved_is_what_the_shell_is_given():
    """Placed and still being placed look identical from out there."""
    said = _DRAFT.split('def payload(')[1].split('\n    def ')[0]
    assert "'at': self.last_used_date and str(self.last_used_date) or ''" in said
    # Not part of the card: it moves on answers that changed nothing, and
    # the card is repainted —and read out loud— whenever it differs.
    mark = _APP.split('function draftMark(')[1].split('\n    function ')[0]
    assert '.at' not in mark
    stamp = _APP.split('function stampDraft(')[1].split('\n    /**')[0]
    assert 'localStorage.setItem(DRAFT_AT, String(at))' in stamp
    assert 'localStorage.removeItem(DRAFT_AT)' in stamp


def test_what_is_owed_is_said_in_the_words_on_the_screen():
    """«date_deadline» in a notification is a notification nobody reads."""
    owed = _DRAFT.split('def _owed_labels(')[1].split('\n    def ')[0]
    assert "field['label']" in owed
    assert "for name in missing:" in owed
    # A list still to pick from is owed too, and it is not in `missing`.
    assert 'for choice in choices:' in owed
    assert "'owed': self._owed_labels(script, missing, choices)" in _DRAFT
    assert "'note': self._attention_note(script, missing, choices)" in _DRAFT
    assert 'def _attention_note(' in _DRAFT
    assert '_("Choose: %s")' in _DRAFT
    assert 'There are more. Say another word to narrow it down.' in _DRAFT
    assert 'if not self.touched:' in _DRAFT.split('def _attention_note')[1].split('def _owed_labels')[0]
    # Without this import the card request dies on the first owed field
    # and the phone closes the button with nothing on screen.
    assert 'from odoo import _, api, fields, models' in _DRAFT


def test_a_sentence_answers_with_the_whole_card_and_not_a_copy_of_it():
    """Two shapes of the same state is one of them going stale."""
    say = _DOOR.split('def draft_say(')[1].split('\n    @http.route')[0]
    assert 'return _json(dict(\n            draft.payload(),' in say
    # Placed, so the shell can tell an empty card from one a sentence hit.
    assert 'touched=True' in say
    assert "'missing': still_missing(" not in say


@android
def test_the_shell_waits_for_it_to_move():
    """Still in the air: do not announce the fields that sentence will fill."""
    watch = _WATCH.split('private fun watchDraft(')[1].split('\n    /**')[0]
    assert 'TurnTail.draftState(origin, apiKey)' in watch
    assert 'optLong("verification_id"' not in _TAIL
    assert 'draft.optBoolean("touched"' in _TAIL
    assert 'draft.optString("note")' in _TAIL
    assert 'state.at == draftAt' in watch
    assert 'state.at.isNotEmpty()' in watch
    # A card just opened owes every field. That list is said once a
    # sentence has landed, including when the page answered first.
    assert 'state.at == draftAt' in watch
    assert 'state.note.isNotEmpty()' in watch
    assert 'state.touched' in watch


@android
def test_a_turn_in_flight_is_watched_even_with_a_card_open():
    """A card on screen must not swallow the turn that is still running."""
    body = _WATCH.split('private fun watch(')[1].split('\n    /**')[0]
    assert body.index('if (inFlight)') < body.index('waitForNumber(')
    assert body.index('if (inFlight)') < body.index('if (draftOpen)')
    assert 'watchDraft(origin, apiKey, brand, title, cue, draftAt)' in body
    # No job number on a script: keep watching the card. Stopping here
    # was the pocket going quiet when a select finished.
    assert 'if (jobId.isNotEmpty())' in body
    listen = body.split('if (jobId.isNotEmpty())')[1].split('if (draftOpen)')[0]
    assert 'tell(' in listen
    assert 'R.string.reply_ready' in listen
    assert 'Notes.draftMoved(' not in _WATCH
    assert 'Notes.replyReady(' not in _WATCH
    assert 'fun tell(' in _NOTES
    assert 'fun draftMoved(' not in _NOTES
    assert 'RingtoneManager' not in _NOTES


@android
def test_result_or_question_is_one_event():
    """Same trigger and sound. The text says what happened."""
    assert 'fun tell(' in _NOTES
    assert 'setContentText(text)' in _NOTES
    for stack in ('values', 'values-es'):
        said = (
            _ROOT / 'android' / 'app' / 'src' / 'main' / 'res' / stack
            / 'strings.xml'
        ).read_text(encoding='utf-8')
        assert 'name="reply_ready"' in said
    watch_list = _WATCH.split('state.listing &&')[1].split('Thread.sleep')[0]
    assert 'state.note.isEmpty()' in watch_list
    assert 'stillPlacing' in watch_list
    assert 'R.string.draft_list_ready' not in watch_list
    # The words come from the server. The shell does not invent a second set.
    assert 'tell(origin, brand, title, cue, state.note)' in _WATCH
    assert 'R.string.draft_owed' not in _WATCH.split('private fun watchDraft(')[1]
    assert 'joinToString' not in _WATCH


def test_the_list_hears_area_and_days_the_way_an_add_does():
    """Code was free text. Area had no catalogue. Days were painted, not ISO."""
    say = _DOOR.split('def list_say')[1].split('def list_run')[0]
    assert '_list_asked(' in say
    assert '_list_filled(' in say
    assert 'as_iso_day(' in say
    asked = _DOOR.split('def _list_asked')[1].split('\ndef ')[0]
    assert 'options_of(' in asked
    assert "'read_as'" in asked
    lookup = _DOOR.split('def _list_lookup')[1].split('\ndef ')[0]
    assert '_list_asked(' in lookup
    assert 'candidates_for(' in lookup
    filled = _DOOR.split('def _list_filled')[1].split('\ndef ')[0]
    assert 'FROM, TO' in filled or 'FROM' in filled


@android
def test_a_list_is_watched_like_an_add():
    """No plan on a list, so waiting cannot be read off a verification id."""
    said = _DRAFT.split('def _listing_payload(')[1].split('\n    def ')[0]
    assert "'waiting': is_ready(spec, values, choices)" in said
    assert 'if not values:' in said
    assert "'listing': True" in said
    start = _DRAFT.split('def start_for(')[1].split('\n    def ')[0]
    assert "('is_listing', '=', bool(listing))" in start
    assert 'if same and not fresh:' in start
    door = _DOOR
    assert 'listing=True' in door.split('def list_open(')[1].split('def list_say(')[0]
    assert 'fresh=True' in door.split('def list_open(')[1].split('def list_say(')[0]
    assert 'draft.keep(' in door.split('def list_say(')[1].split('def list_run(')[0]
    finish = door.split('def _finish_draft(')[1].split('\n    @http.route')[0]
    assert 'if draft.is_listing:' in finish
    tail = _TAIL.split('fun draftState(')[1].split('\n    private fun ')[0]
    assert 'draft.has("waiting")' in tail
    assert 'optBoolean("listing"' in tail


@android
def test_a_list_of_fields_does_not_fit_on_one_line():
    note = _NOTES.split('private fun post(')[1].split('\n    fun ')[0]
    assert 'BigTextStyle().bigText(text)' in note


@android
def test_the_stamp_travels_with_the_rest():
    told = _MAIN.split('private fun tellWhenTurnEnds(')[1].split('\n    /**')[0]
    assert 'draftAt?.trim().orEmpty()' in told
    assert 'script, flying' in told
    assert 'const val DRAFT_OPEN_KEY = "secretary_draft_open"' in _MAIN
    assert "localStorage.setItem(DRAFT_OPEN, '1')" in _APP


def test_the_phone_sends_the_list_by_number_not_by_copy():
    """Two copies of the filter is one of them going stale in a pocket."""
    say = _APP.split('async function listSay(')[1].split('\n    function paintListResult')[0]
    assert 'draft_id: id' in say
    assert 'values: draft.values' not in say
    run = _APP.split('async function listRun(')[1].split('\n    /**')[0]
    assert 'draft_id: id' in run
    assert 'paintListResult(data.html, data)' in run
    assert 'paintListResult(data.html, data.more)' not in run
    assert "t('draft_more'" not in run
    assert 'overLimitNote(data)' in run
    assert 'closeDraft();' not in run
    assert 'closeDraft(true)' not in run
    painted = _APP.split('function paintListResult(')[1].split('\n    async function ')[0]
    assert "list-kept" in painted
    assert "t('draft_more'" not in painted
    assert 'overLimitNote(data)' in painted
    assert 'foldListTable(li, data)' in painted
    assert 'function foldWrap' in _APP
    assert 'function overLimitNote' in _APP
    assert 'data.limit' in _APP.split('function overLimitNote(')[1].split('\n    function ')[0]
    assert '100' not in _APP.split('function overLimitNote(')[1].split('\n    /**')[0]
    assert 'function foldAt' in _APP
    assert 'branding.fold_at' in _APP
    fold = _APP.split('function foldWrap(')[1].split('\n    function ')[0]
    assert 'list-fold' in fold
    assert 'open = true' in fold
    assert 'els.log.appendChild(li)' in painted
    assert 'scrollThread()' in painted
    look = _APP.split('async function refreshDraft(')[1].split('\n    /**')[0]
    skip = look.split('if (draft &&')[1].split('return')[0]
    assert 'draft.finding' in skip
    assert 'draft.listing' not in skip
    assert 'listDraft.picking' in look


@android
def test_the_list_card_is_its_own_row():
    """Opening an add used to steal the filter. The table already survived."""
    opened = _DRAFT.split('def open_for(')[1].split('def listing_for(')[0]
    assert "('is_listing', '=', False)" in opened
    listed = _DRAFT.split('def listing_for(')[1].split('def mine(')[0]
    assert "('is_listing', '=', True)" in listed
    start = _DRAFT.split('def start_for(')[1].split('\n    def ')[0]
    assert 'open_for(user).unlink()' not in start
    assert "('is_listing', '=', bool(listing))" in start
    door = _DOOR
    assert "payload['listing'] = listed" in door
    assert "'listing': listed" in door.split('def draft_state(')[1].split('def draft_done(')[0]
    open_list = _APP.split('async function openList(')[1].split(
        '\n    async function listSay',
    )[0]
    # Choosing List from the button drops the card that was open.
    # Coming back still reads whatever row is left.
    assert 'if (draft) closeDraft()' in open_list
    assert 'closeDraft(true)' not in open_list
    assert "getElementById('list-filter')" in _APP
    assert 'function paintListFilter' in _APP
    run = _APP.split('async function listRun(')[1].split('\n    /**')[0]
    assert 'values: listDraft.values' in run
    assert 'paintListFilter()' in run
    painted = _APP.split('function paintListResult(')[1].split('\n    async function ')[0]
    assert 'list-kept' in painted
    shut = _APP.split('function closeList(')[1].split('\n    /**')[0]
    assert "getElementById('list-filter')" in shut
    assert "getElementById('list-result')" not in shut
    tail = _TAIL.split('fun draftState(')[1].split('\n    private fun ')[0]
    assert 'optJSONObject("listing")' in tail


def test_a_listing_keeps_its_filter_above_the_rows():
    """The loupe starts another list from those parameters. The table stays."""
    painted = _APP.split('function paintListQuery(')[1].split('\n    function ')[0]
    assert 'list-query' in painted
    assert 'list-refine' in painted
    assert 'LOUPE' in painted
    assert 'PENCIL' not in painted
    assert 'wakeList(li)' in painted
    assert 'list-body' in _APP.split('function paintListResult(')[1].split(
        '\n    function paintSnapshotFields',
    )[0]
    opened = _APP.split('async function wakeList(')[1].split(
        '\n    /**',
    )[0]
    assert 'opts.seed' not in _APP.split('async function openList(')[1].split(
        '\n    async function listSay',
    )[0]
    assert 'query.values' in opened
    door = _DOOR.split('def list_open(')[1].split('def list_say(')[0]
    assert 'seed_values' in door
    assert 'touched=True' in door
    assert 'name != PICKING' in door
    stored = _DOOR.split('def _list_query(')[1].split('\ndef ')[0]
    assert "'lines'" in stored
    assert 'write_table(tid, html, kind.key, query)' in _DOOR
    assert "body['query'] = query" in _DOOR
    kept = (
        _ROOT / 'common' / 'models' / 'secretary_session.py'
    ).read_text(encoding='utf-8')
    assert "table['query'] = query" in kept
