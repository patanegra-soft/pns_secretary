# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""Capture kinds: tickets is the first plug; another addon plugs in without Secretary naming it."""
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_COMMON = _ROOT / 'common'
_MIXIN = (_COMMON / 'models' / 'secretary_capture.py').read_text(encoding='utf-8')
_BATCH = (_COMMON / 'models' / 'secretary_scan_batch.py').read_text(encoding='utf-8')
_CTRL = (_COMMON / 'controllers' / 'secretary.py').read_text(encoding='utf-8')
_JS = (_COMMON / 'static' / 'src' / 'app' / 'js' / 'app.js').read_text(encoding='utf-8')


def _body(src, name):
    return src.split('def %s(' % name)[1].split('\n    def ')[0]


def test_a_kind_is_found_by_its_code_not_by_name():
    assert "getattr(cls, '_secretary_capture_code', None)" in _MIXIN
    for word in ('cmms', 'work.report', 'parte'):
        assert word not in _MIXIN
        assert word not in _BATCH
        assert word not in _CTRL


def test_secretary_brings_no_kind_of_its_own():
    """Tickets plug in from Billables; the old table is no capture kind."""
    assert 'default=' not in _BATCH.split('capture_kind = fields.Char(')[1].split(')')[0]
    for py in (_COMMON / 'models').glob('*.py'):
        text = py.read_text(encoding='utf-8')
        if py.name != 'secretary_capture.py':
            assert '_secretary_capture_code =' not in text, py.name


def test_a_new_pile_says_its_kind():
    opened = _body(_BATCH, 'open_for')
    assert 'def open_for(self, user, session, kind):' in _BATCH
    assert 'if not kind:' in opened
    assert "'tickets'" not in opened
    assert "'tickets'" not in _body(_BATCH, '_capture_model')
    door = _CTRL.split('def batch_open(')[1].split('@http.route')[0]
    assert door.count("'tickets'") == 1
    assert 'offline outbox' in door
    pile = _JS.split('function ensurePile(')[1].split('\n    }\n')[0]
    assert 'if (!li.dataset.capture)' in pile
    assert "'tickets'" not in pile


def test_the_pile_asks_its_kind_to_read_save_and_lock():
    assert '_capture_message()' in _body(_BATCH, '_drain')
    assert '_capture_save(line, content)' in _body(_BATCH, '_save_read')
    assert '_capture_account(self)' in _body(_BATCH, '_account_of')
    assert '_capture_refresh(self)' in _body(_BATCH, 'phone_payload')
    assert 'unfinished=unfinished' in _body(_BATCH, '_drain')


def test_the_pile_and_its_doors_name_no_ticket():
    for src in (_BATCH, _CTRL.split('def batch_choose(')[1].split('def batch_add(')[0]):
        assert 'secretary.ticket' not in src
        assert "'pago'" not in src
        assert '_is_tickets' not in src
    assert '/secretary/tickets/deliver' not in _CTRL
    assert '/secretary/tickets/deliver' not in _JS
    for name in ('batch_link', 'batch_unlink'):
        body = _CTRL.split('def %s(' % name)[1].split('@http.route')[0]
        assert '_capture_%s(' % name.split('_')[1] in body


def test_a_kind_the_user_may_not_start_opens_nothing():
    opened = _body(_BATCH, 'open_for')
    assert 'model._capture_offered(user)' in opened
    assert "'error': 'not_offered'" in _CTRL


def test_choose_and_deliver_go_through_the_owners_pile():
    for name in ('batch_choose', 'batch_deliver'):
        body = _CTRL.split('def %s(' % name)[1].split('@http.route')[0]
        assert 'env_for_api_key(payload=payload)' in body
        assert 'self._batch_for(env' in body


def test_the_phone_paints_the_kinds_it_was_given():
    assert 'captureKinds = data.captures || []' in _JS
    assert 'kind: li.dataset.capture,' in _JS
    assert "'/secretary/batch/choose'" in _JS
    assert "'/secretary/batch/deliver'" in _JS
    assert "cell.classList.toggle('is-ask', asking)" in _JS
