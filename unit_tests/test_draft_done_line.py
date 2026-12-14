# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""What a finished script says, which is one line.

The long card the engine writes answers a sentence nobody knew the shape
of. Here the shape was on screen the whole time —it is the script— so
reading it back is reading the user their own dictation, with the one new
thing in it, the reference the instance just gave the record, buried in
the middle of what they already knew.
"""
from pathlib import Path

from _pack import engine_file

_ROOT = Path(__file__).resolve().parents[1]
_JS = (
    _ROOT / 'common' / 'static' / 'src' / 'app' / 'js' / 'app.js'
).read_text(encoding='utf-8')
_DOOR = (
    _ROOT / 'common' / 'controllers' / 'secretary.py'
).read_text(encoding='utf-8')
_UI = (
    _ROOT / 'common' / 'utils' / 'pwa_ui.py'
).read_text(encoding='utf-8')
_KIND = (
    _ROOT / 'common' / 'models' / 'secretary_draft_kind.py'
).read_text(encoding='utf-8')


def test_the_name_people_use_is_not_the_id():
    """Nobody sees an id in Odoo, so it answers no question anyone has."""
    card = engine_file('common/utils/ack_record_card.py').read_text(encoding='utf-8')
    ref = card.split('def record_reference(')[1].split('\ndef ')[0]
    assert 'instance_assigned_fields(rec)' in ref
    assert 'rec.display_name' in ref
    assert 'rec.id' not in ref


def test_the_gender_belongs_to_the_word_and_not_to_the_app():
    """«Aviso creada» is wrong and no rule the phone holds knows why."""
    line = _UI.split('def draft_done_line(')[1]
    assert "kind.headings().get('updated' if editing else 'created')" in line
    # Nowhere to say it: a sentence that names no gender at all.
    assert "'Updated: %s %s' if editing else 'Created: %s %s'" in line
    assert "_('Created: %s %s')" in _UI
    assert "_('Updated: %s %s')" in _UI
    # Said by the script for that job: the one that creates closes one way
    # and the one that changes closes another.
    assert "(JOB_ADD, 'new', 'created')" in _KIND
    assert "(JOB_EDIT, 'edit', 'updated')" in _KIND


def test_it_is_said_in_the_language_of_the_phone():
    line = _UI.split('def draft_done_line(')[1]
    assert 'pwa_lang(env, httprequest, user=user)' in line
    assert '_code(ctx_env, source)' in line
    for stack, name in (('owl1', 'es.po'), ('owl2', 'es.po')):
        said = (
            _ROOT / 'stacks' / stack / 'pns_secretary' / 'i18n' / name
        ).read_text(encoding='utf-8')
        assert 'msgid "Created: %s %s"' in said
        assert 'msgid "Updated: %s %s"' in said


def test_a_record_the_script_is_not_about_is_not_named_by_it():
    """A plan can write more than one thing; only one of them is the card."""
    done = _DOOR.split('def draft_done(')[1].split('\n    @http.route')[0]
    assert "if model != kind.model_name:" in done
    assert "'other_record'" in done


def test_the_long_card_gives_way_to_the_line():
    marked = _JS.split('async function resolveMarked')[1].split('\n    /**')[0]
    assert "!closed && action !== 'cancel'" in marked
    assert 'tellDraftDone(res)' in marked
    assert 'else if (showOutcome(res)) told += 1;' in marked
    # The script already named it. The long card would name it again.
    assert 'paintTrace(res.trace, true)' in marked
    told = _JS.split('async function tellDraftDone')[1].split('\n    /**')[0]
    assert "postJson('/secretary/draft/done'" in told
    assert 'paintTrace(trace, true)' in told
    assert 'openOdooLink(data.record)' in told
    assert 'recordChips([data.record])' not in told
    # Nothing to say is the ordinary outcome, not silence.
    assert 'return false;' in told


def test_the_card_and_the_line_stay_in_the_thread():
    """The next look reads the thread. A card that is only on screen is gone."""
    session = (
        _ROOT / 'common' / 'models' / 'secretary_session.py'
    ).read_text(encoding='utf-8')
    kept = session.split('def append_trace(')[1].split('\n    def ')[0]
    assert "'trace': {'lines': kept}" in kept
    assert "kept_record['key'] = key.strip()" in kept
    assert "'timestamp': now" in kept
    draft = (
        _ROOT / 'common' / 'models' / 'secretary_draft.py'
    ).read_text(encoding='utf-8')
    assert 'def filled_lines(' in draft
    finish = _DOOR.split('def _finish_draft(')[1].split('\n    @http.route')[0]
    assert "outcome == 'cancelled'" in finish
    assert "_code(ctx, 'Cancelled.')" not in finish
    assert "if outcome == 'cancelled':" in finish
    assert 'draft_done_line(' in finish
    assert 'session.append_trace(' in finish
    assert 'title=title' in finish
    paint = _JS.split('function paintTrace(')[1].split('function formatWhen')[0]
    assert "className = 'draft-head'" in paint
    # The PIN context is English. The sentence lives on the template.
    assert '_phone_env(env)' in finish
    assert 'draft.with_env(env)' in finish
    # A write names no new row. The card already knows which record it was.
    found = _DOOR.split('def _record_for_draft(')[1].split('\ndef ')[0]
    assert 'draft.record_id' in found
    written = _DOOR.split('def _written_record(')[1].split('\ndef ')[0]
    # The plan wrote on another cursor. This snapshot is from before that.
    assert 'env.cr.commit()' in written
    assert 'sleep' not in written
    looking = _DOOR.split('def draft_find(')[1].split('\n    @http.route')[0]
    assert '_phone_env(env)' in looking
    # Confirm is another class. A method only the draft door has dies
    # there, and the phone calls the crash a network error.
    resolve = _DOOR.split('def _resolve(')[1].split('\n    @http.route')[0]
    assert '_draft_for_plan(' in resolve
    assert 'self._draft_for_plan' not in resolve
    assert 'self._finish_draft' not in resolve
    # Correcting the card rewrites the same authorisation. It is not a
    # cancellation, so it does not ask the cancel door to stay quiet.
    assert "payload.get('keep_script')" not in _DOOR
    assert 'keep_script' not in _JS
    assert 'replace_verification_id=' in _DOOR
    paint = _JS.split('function paintTrace(')[1].split('\n    function ')[0]
    assert "className = 'trace-when'" in paint
    assert 'openOdooLink(trace.record)' in paint
    assert 'row.name' not in paint
    load = _JS.split('function paintStoredMessages')[1].split('\n    /**')[0]
    assert 'm.trace' in load
    assert 'paintStoredMessages(data.messages)' in _JS.split(
        'async function loadSession',
    )[1].split('\n    async function ')[0]
    opened = _JS.split('async function openDraft')[1].split('\n    /**')[0]
    assert 'paintTrace(data.left, true)' in opened
    when = (
        _ROOT / 'common' / 'static' / 'src' / 'app' / 'css' / 'app.css'
    ).read_text(encoding='utf-8').split('.trace-when')[1].split('}')[0]
    assert 'font-size: 12px' in when


def test_it_is_read_out_loud_like_anything_else():
    paint = _JS.split('function paintTrace(')[1].split('function formatWhen')[0]
    assert 'if (speakIt && text)' in paint
    assert 'speak(text)' in paint
    assert "playCue('ready')" in paint
    assert 'tellPocket(text)' in paint


def test_the_engine_stops_saying_it_twice():
    """«Done, the write operation ‹grúa pórtico…›» over a card that says it."""
    folder = engine_file('common/controllers/__init__.py').parent
    plan = '\n'.join(
        p.read_text(encoding='utf-8') for p in sorted(folder.glob('safe_plan*.py'))
    )
    made = plan.split('def build_user_ack_message(')[1].split('\ndef ')[0]
    assert 'lines = []' in made
    # Kept for a plan whose rows say nothing: silence reads as nothing ran.
    assert 'if not lines:' in made
    # A record changed is worth reading too, not «1 record(s) on crm.lead».
    assert "said=_ack_tr(env, _('Updated: %s'))" in made
