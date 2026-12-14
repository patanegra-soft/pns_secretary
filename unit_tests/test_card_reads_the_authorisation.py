# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""A card validated on another screen is not still waiting on the phone.

The authorisation is one row in ai.safe.operation. The toast,
Authorizations and the card are buttons on it. The card used to trust that
it still held a code, so a notice validated elsewhere stayed «complete:
modify or validate» on the walkie.
"""
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_DOOR = (
    _ROOT / 'common' / 'controllers' / 'secretary.py'
).read_text(encoding='utf-8')
_APP = (
    _ROOT / 'common' / 'static' / 'src' / 'app' / 'js' / 'app.js'
).read_text(encoding='utf-8')


def _settle():
    return _DOOR.split('def _settle_plan_resolved_elsewhere(')[1].split(
        '\ndef ',
    )[0]


def test_the_card_reads_the_row():
    body = _settle()
    assert "env['ai.safe.operation'].sudo().search(" in body
    assert "('verification_id', '=', code)" in body
    # Someone else's code is not this user's card to close.
    assert 'op.user_id.id != env.uid' in body
    # Still waiting, or being written right now: leave it alone.
    assert "op.status in ('pending', 'confirmed')" in body


def test_executed_closes_it_as_the_phone_confirm_does():
    body = _settle()
    # Read what the execute wrote down. This door never runs a plan alone.
    assert 'resolve_execute' not in body
    assert 'op.result_info' in body
    assert 'collect_ack_records(results, env=env)' in body
    assert '_record_for_draft(env, draft, records)' in body
    assert "_finish_draft(env, draft, session, 'done', record=record)" in body
    assert "_finish_draft(env, draft, session, 'cancelled')" in body


def test_it_is_read_where_the_phone_reads_the_card():
    session = _DOOR.split('def session_get(')[1].split('\n    @http.route')[0]
    assert '_settle_plan_resolved_elsewhere(env, rec)' in session
    # Before the thread is built, so the closing line is in it.
    assert session.index('_settle_plan_resolved_elsewhere') < session.index(
        "'messages': _messages_for_phone(rec)",
    )
    state = _DOOR.split('def draft_state(')[1].split('\n    @http.route')[0]
    assert '_settle_plan_resolved_elsewhere(env, session)' in state
    assert "out['trace'] = trace" in state


def test_coming_back_paints_the_closing_line():
    back = _APP.split('async function refreshDraft')[1].split('\n    /**')[0]
    assert 'paintTrace(data.trace, true)' in back
    assert 'loadPending()' in back
