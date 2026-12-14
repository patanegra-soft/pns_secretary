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


def test_walkie_session_keeps_last_query_not_chatboo():
    assert 'last_query_code' in _SESS
    assert 'last_query_data' in _SESS
    assert 'last_query_data_date' in _SESS
    assert 'last_domain_codes' in _SESS
    assert 'def get_fresh_query_data' in _SESS
    assert 'def get_last_domain_payload' in _SESS
    assert 'def remember_engine_reuse' in _SESS
    assert '_QUERY_DATA_TTL_HOURS = 24' in _SESS
    assert 'chatboo.session' not in _SESS
    assert 'chatboo_session_id' not in _SESS
    assert 'pns_ai_chatboo' not in _SESS
    assert 'def list_for_user' in _SESS
    assert 'def delete_owned' in _SESS
    assert '_LIST_LIMIT = 30' in _SESS


def test_turn_reinjects_prior_query_into_the_engine():
    assert 'prior_query_code' in _CTRL
    assert 'prior_query_data' in _CTRL
    assert 'prior_domain_codes' in _CTRL
    assert "ev == 'query_code'" in _CTRL
    assert "ev == 'query_data'" in _CTRL
    assert "ev == 'domain_codes'" in _CTRL
    assert 'remember_engine_reuse' in _CTRL
    assert 'get_fresh_query_data' in _CTRL
    assert "run_stream(message, history, None" in _CTRL
    assert 'chatboo_session_id' not in _CTRL
    assert 'chatboo.session' not in _CTRL
    assert '/secretary/sessions' in _CTRL
    assert '/secretary/sessions/create' in _CTRL
    assert '/secretary/sessions/delete' in _CTRL
    assert "payload.get('action') == 'clear'" in _CTRL
    door = _CTRL.split('def session_get')[1].split('\n    @http.route')[0]
    assert 'get_or_create_for(env.user, sid or None)' in door
    assert "'session_missing'" not in door
    named = _SESS.split('def get_or_create_for')[1].split('def list_payload')[0]
    assert 'found = self.for_user(user, session_id)' in named
    assert 'return found' in named
    assert 'return self.create_fresh(user)' in named
    assert 'def _copy_pick' in _CTRL
    assert "'pick': pick" in _CTRL
    assert '/chatboo/sessions' not in _CTRL
    stream = _CTRL.split('def _stream_turn')[1].split('def _iter_turn')[0]
    assert "'prior_query_data'" in stream
    assert "'prior_domain_codes'" in stream
