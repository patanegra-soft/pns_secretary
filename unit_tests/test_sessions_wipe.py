# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""A month of threads is not emptied one × at a time."""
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
_UI = (
    _ROOT / 'common' / 'utils' / 'pwa_ui.py'
).read_text(encoding='utf-8')
_CSS = (
    _ROOT / 'common' / 'static' / 'src' / 'app' / 'css' / 'app.css'
).read_text(encoding='utf-8')


def test_only_the_ones_this_user_owns():
    body = _SESSION.split('def delete_all_owned')[1].split('\n    def ')[0]
    assert "[('user_id', '=', user.id)]" in body
    assert 'rows.unlink()' in body


def test_the_door_asks_who_is_knocking():
    door = _CTRL.split('def sessions_delete_all')[1].split('\n    def ')[0]
    assert 'env_for_api_key' in door
    assert '_door_reject' in door
    assert 'delete_all_owned(env.user)' in door
    assert '_log_door' in door


def test_it_is_asked_before_it_happens():
    ask = _JS.split('function askDeleteAllSessions')[1].split('\n    async ')[0]
    assert "'delete_all_ask'" in ask
    assert 'String(count)' in ask  # how many, so the number is what is agreed
    assert 'deleteAllSessions' in ask
    wipe = _JS.split('async function deleteAllSessions')[1].split('\n    async ')[0]
    assert "'/secretary/sessions/delete_all'" in wipe
    # The thread it was in went with the rest.
    assert 'localStorage.removeItem(SID)' in wipe
    assert 'if (draft) closeDraft(true);' in wipe
    assert 'if (listDraft) closeList(true);' in wipe


def test_a_cleared_or_new_thread_does_not_inherit_the_script():
    """The live card is this user's, not the thread's."""
    door = _CTRL.split('def _drop_open_scripts')[1].split('\ndef _list_pair')[0]
    assert "('user_id', '=', env.user.id)" in door
    assert "_finish_draft(env, rec, session, 'cancelled')" in door
    clear = _CTRL.split("payload.get('action') == 'clear'")[1].split('elif is_post')[0]
    assert '_drop_open_scripts(env, rec)' in clear
    assert 'rec.delete_owned(env.user)' in clear
    assert 'Session.create_fresh(env.user)' in clear
    made = _CTRL.split('def sessions_create')[1].split('\n    @http.route')[0]
    assert '_drop_open_scripts(env, old)' in made
    assert 'create_fresh(env.user)' in made
    assert 'get_or_create_for(env.user)' not in made
    gone = _CTRL.split('def sessions_delete_all')[1].split('\n    def ')[0]
    assert '_drop_open_scripts(env)' in gone
    start = _JS.split('async function createSession')[1].split('\n    async ')[0]
    assert 'if (draft) closeDraft(true);' in start
    assert 'if (listDraft) closeList(true);' in start
    chat = _JS.split('async function clearChat')[1].split('\n    on(els.speak')[0]
    assert 'if (draft) closeDraft(true);' in chat
    assert 'if (listDraft) closeList(true);' in chat


def test_it_is_always_in_the_same_place():
    """One that comes and goes is one nobody trusts is there."""
    body = _JS.split('async function showSessions')[1].split('\n    function ')[0]
    assert 'if (rows.length)' in body
    assert "t('delete_all_sessions'" in body


def test_it_is_not_stretched_into_a_band_by_the_card():
    """Every button in a float card is told to grow; this one must not."""
    wipe = _CSS.split('.float-card .session-wipe {')[1].split('}')[0]
    assert 'flex: 0 0 auto' in wipe
    assert 'background: transparent' in wipe


def test_it_says_so_in_both_languages():
    assert "'delete_all_sessions': 'Delete all'" in _UI
    assert "'delete_all_ask'" in _UI
    for po, name in (('owl1', 'es.po'), ('owl2', 'es.po')):
        text = (
            _ROOT / 'stacks' / po / 'pns_secretary' / 'i18n' / name
        ).read_text(encoding='utf-8')
        assert 'msgid "Delete all"' in text
        assert 'msgid "Delete every session? There are %s."' in text
