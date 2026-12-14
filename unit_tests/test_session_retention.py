# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""Secretary threads wait for retention; deleting the user does not wipe them."""
from __future__ import annotations

from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]


def test_session_user_set_null_and_retention_cron():
    src = (_ROOT / 'common' / 'models' / 'secretary_session.py').read_text(
        encoding='utf-8',
    )
    field = src.split('user_id = fields.Many2one(', 1)[1].split(')', 1)[0]
    assert "ondelete='set null'" in field
    assert 'required=True' not in field
    assert "RETENTION_PARAM = 'pns_secretary.session_retention_days'" in src
    for stack in ('owl1', 'owl2', 'owl3'):
        base = _ROOT / 'stacks' / stack / 'pns_secretary'
        xml = (base / 'data' / 'secretary_session_cron.xml').read_text(
            encoding='utf-8',
        )
        assert 'model._cron_purge_old_sessions()' in xml
        assert ('name="numbercall"' in xml) == (stack == 'owl1')
        manifest = (base / '__manifest__.py').read_text(encoding='utf-8')
        assert "'data/secretary_session_cron.xml'" in manifest
