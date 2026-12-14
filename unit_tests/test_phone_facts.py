# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""The phone says what it is, and its accreditation keeps it for whoever fixes it."""
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_JS = (_ROOT / 'common' / 'static' / 'src' / 'app' / 'js' / 'app.js').read_text(encoding='utf-8')
_CTRL = (_ROOT / 'common' / 'controllers' / 'secretary.py').read_text(encoding='utf-8')


def _fn(name):
    return _JS.split('function %s(' % name)[1].split('\n    function ')[0]


def test_the_pwa_asks_chrome_for_the_real_model():
    facts = _fn('deviceFacts')
    assert 'getHighEntropyValues' in facts
    assert "'model'" in facts and "'platformVersion'" in facts
    assert 'if (deviceAsked) return deviceAsked;' in facts


def test_the_session_carries_it():
    load = _JS.split('async function loadSession(')[1].split('\n    async function ')[0]
    assert 'body.device = await deviceFacts()' in load


def test_the_server_keeps_it_on_this_phones_accreditation():
    note = _CTRL.split('def _note_phone(')[1].split('\ndef ')[0]
    assert '_by_secret(_grant_secret(payload), env.user)' in note
    assert 'env.cr.savepoint()' in note
    assert '_note_device(' in note
    session = _CTRL.split('def session_get(')[1].split('\n    @http.route')[0]
    assert session.index('_accreditation(env, payload)') < session.index('_note_phone(env, payload)')


def test_a_new_row_is_named_and_noted_like_the_old_ones():
    """The same phone reads the same in the list, waiting or accredited."""
    asks = _CTRL.split('def _accreditation(')[1].split('\ndef ')[0]
    assert '_phone_label(_phone_facts(payload))' in asks
    assert asks.index('_enroll(') < asks.index('_note_phone(env, payload, grant)')
