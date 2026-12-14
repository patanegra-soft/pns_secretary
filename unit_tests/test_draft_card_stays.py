# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""Sent, the script stays: as what was dictated, and as what can be fixed."""
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_JS = (
    _ROOT / 'common' / 'static' / 'src' / 'app' / 'js' / 'app.js'
).read_text(encoding='utf-8')
_UI = (_ROOT / 'common' / 'utils' / 'pwa_ui.py').read_text(encoding='utf-8')


def _fn(name):
    return _JS.split('function %s(' % name)[1].split('\n    /**')[0]


def test_a_finished_script_is_not_taken_off_the_screen():
    """It is the whole record written down in the words it was said in."""
    made = _JS.split('async function draftCreate')[1].split('\n    function ')[0]
    assert 'settleDraft((data.plan || {}).verification_id)' in made


def test_cancelling_an_add_or_an_edit_asks_first():
    """The tap used to throw the card away. A plan already waiting went with it."""
    paint = _JS.split('function paintDraft')[1].split('\n    function ')[0]
    assert 'askCancelDraft' in paint
    assert "on(no, 'click', function () { closeDraft(); });" not in paint
    ask = _fn('askCancelDraft')
    assert "t('cancel_card', 'Cancel this card?')" in ask
    assert 'askConfirm' in ask
    assert '!draft.touched && !draft.sent' in ask
    assert ask.index('closeDraft()') < ask.index('askConfirm')
    assert 'draft.listing' in ask
    go = _fn('confirmCancelDraft')
    assert "'/secretary/verification/cancel'" in go
    assert 'keep_script' not in go
    assert 'closeDraft()' in go
    assert 'releaseDraft()' in go
    assert go.index('closeDraft()') < go.index("'/secretary/verification/cancel'")


def test_what_is_said_next_still_lands_on_it():
    """«El comercial es fulano, no mengano» said at the authorisation.

    Dropped the moment it was sent, the sentence went off to the engine as
    a question —or nowhere at all, with the microphone shut— and the only
    way back was cancelling and dictating the whole thing again.
    """
    settle = _fn('settleDraft')
    assert 'draft.sent = true' in settle
    assert 'draft.card = verificationId' in settle
    assert "t('draft_sent'" in settle
    assert "'draft_sent'" in _UI
    # The microphone stays open on a script, whichever mode this is.
    assert "flavourNow() === 'plain' && !draft" in _JS
    # And a sentence goes to the script while there is one.
    assert 'draftSay(text);' in _JS


def test_fixing_it_rewrites_the_authorisation_already_waiting():
    """Two of the same record waiting to be authorised is the other bug.

    Cancelling the first and opening a second left a cancelled row and,
    when the second did not land, nothing to accept.
    """
    made = _JS.split('async function draftCreate')[1].split('\n    function ')[0]
    assert 'dropCard' not in made
    assert "'/secretary/verification/cancel'" not in made
    door = (
        _ROOT / 'common' / 'controllers' / 'secretary.py'
    ).read_text(encoding='utf-8')
    propose = door.split('def _propose_draft(')[1].split('\n    @http.route')[0]
    assert 'replace_verification_id=' in propose


def test_answering_the_card_is_what_ends_the_script():
    resolve = _JS.split('async function resolveMarked')[1].split('\n    /**')[0]
    assert 'draft.card === cards[i].verification_id' in resolve
    assert 'releaseDraft()' in resolve
    # The lasting copy is the trace, written before the live card goes.
    assert resolve.index('paintTrace(res.trace, true)') < resolve.index(
        'releaseDraft()',
    )
    free = _fn('releaseDraft')
    assert 'card.remove();' in free
    assert 'draft = null;' in free
    # Dropping the row from here would write Cancelled under a record
    # that was just created.
    assert 'dropDraft(' not in free


def test_one_already_sent_comes_back_as_one_already_sent():
    """Read as still being dictated, it would send itself a second time."""
    shown = _fn('showDraft')
    assert 'sent: !!state.verification_id' in shown
    # Nothing is asked of a card that is waiting on you.
    assert shown.index('if (draft.sent)') < shown.index('draftDone();')


def test_cancel_is_the_one_that_takes_it_away():
    shut = _fn('closeDraft')
    assert 'card.remove();' in shut
