# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""A half dictated record is still there after the home button.

It used to be kept on the phone, which is the one place Android is free to
throw away: the web view goes the moment the app does, and with it went
everything that had been said. It is a row on the server now, so coming
back is a question with an answer instead of a hope.
"""
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_APP = (
    _ROOT / 'common' / 'static' / 'src' / 'app' / 'js' / 'app.js'
).read_text(encoding='utf-8')
_MODEL = (
    _ROOT / 'common' / 'models' / 'secretary_draft.py'
).read_text(encoding='utf-8')


def test_the_plan_code_is_kept_as_the_text_it_is():
    """CREA00000054 is not a number. int() of it was the line on the card."""
    assert 'verification_id = fields.Char' in _MODEL
    assert 'int(verification_id' not in _MODEL
    assert 'ALTER COLUMN verification_id TYPE varchar' in _MODEL
    said = _MODEL.split('def payload(')[1].split('\n    def ')[0]
    assert "'verification_id': self.verification_id or ''" in said


def test_what_was_said_lives_where_the_phone_cannot_take_it():
    assert "_name = 'secretary.draft'" in _MODEL
    for field in ('user_id', 'kind_id', 'record_id', 'is_listing', 'values_json',
                  'labels_json', 'choices_json', 'touched',
                  'verification_id', 'last_used_date'):
        assert '%s = fields.' % field in _MODEL


def test_the_phone_keeps_none_of_it():
    """Two copies of the same thing is one of them going stale."""
    for gone in ('rememberDraft', 'forgetDraft', 'savedDraft', 'resumeDraft'):
        assert 'function %s' % gone not in _APP
    # The key stays only to clear what the old version left behind. What
    # is written is DRAFT_AT, which is not the card but when it last moved.
    # Clear on boot, on drop, and when the card finishes: three places,
    # one leftover key. None of them write the card back onto the phone.
    assert _APP.count("localStorage.removeItem(DRAFT)") == 3
    assert 'localStorage.setItem(DRAFT,' not in _APP
    assert 'localStorage.setItem(DRAFT_AT' in _APP


def test_every_answer_is_written_down_where_it_lands():
    """The server, on the same call that worked out what was said."""
    said = _APP.split('async function draftSends')[1].split('\n    function ')[0]
    assert "postJson('/secretary/draft/say'" in said
    picked = _APP.split('function draftPick')[1].split('\n    /**')[0]
    assert 'draftSends({' in picked
    assert 'chose: { field: field, id: row.id, name: row.name }' in picked
    assert 'draft_placing' not in picked
    landed = said.split('draft.touched = true')[1].split('draftDone()')[0]
    assert 'draft.busy = false' in landed


def test_the_card_is_painted_from_what_the_server_says():
    shown = _APP.split('function showDraft')[1].split('\n    /**')[0]
    for read in ('state.draft_id', 'state.values', 'state.labels',
                 'state.choices', 'state.missing', 'state.touched',
                 'state.verification_id'):
        assert read in shown
    # Finished while the phone was away: it still has to be authorised.
    assert 'draftDone();' in shown


def test_coming_back_asks_how_it_stands():
    back = _APP.split('async function refreshDraft')[1].split('\n    /**')[0]
    assert "postJson('/secretary/draft/state'" in back
    assert 'showDraft(add)' in back
    assert 'data.listing' in back
    assert 'showList(listed)' in back
    # Gone from over there means gone from here.
    assert 'closeDraft(true)' in back
    assert 'closeList(true)' in back
    seen = _APP.split("on(document, 'visibilitychange'")[1].split('});')[0]
    assert 'refreshDraft()' in seen


def test_the_cold_start_finds_it_in_the_session():
    """One answer for the turn being thought and the card being dictated."""
    start = _APP.split('async function loadSession')[1].split(
        '\n    async function ',
    )[0]
    assert 'if (data.draft && !draft)' in start
    assert 'if (data.listing && !listDraft)' in start
    assert 'showList(data.listing)' in start
    assert 'showDraft(data.draft)' in start


def test_it_is_dropped_once_it_is_over():
    shut = _APP.split('function closeDraft')[1].split('\n    /**')[0]
    assert 'dropDraft(id)' in shut
    door = (
        _ROOT / 'common' / 'controllers' / 'secretary.py'
    ).read_text(encoding='utf-8')
    finish = door.split('def _finish_draft(')[1].split('\n    @http.route')[0]
    assert 'draft.sudo().unlink()' in finish


def test_nobody_comes_back_to_one_from_last_month():
    """One per family: `ir.cron` is not the same table in both.

    Odoo 19 dropped `numbercall`, and a data file naming it stops the
    whole registry from loading; Odoo 14 defaults it to one, which is a
    daily sweep that sweeps once. Neither can be written in a shared file.
    """
    assert 'def sweep_stale' in _MODEL
    assert not (_ROOT / 'common' / 'data' / 'secretary_draft_cron.xml').exists()
    for stack, keeps in (('owl1', True), ('owl2', False)):
        cron = (
            _ROOT / 'stacks' / stack / 'pns_secretary' / 'data'
            / 'secretary_draft_cron.xml'
        ).read_text(encoding='utf-8')
        assert 'model.sweep_stale()' in cron
        assert ('<field name="numbercall"' in cron) is keeps
        assert 'data/secretary_draft_cron.xml' in (
            _ROOT / 'stacks' / stack / 'pns_secretary' / '__manifest__.py'
        ).read_text(encoding='utf-8')
