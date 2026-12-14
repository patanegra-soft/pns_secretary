# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""Stored walkie HTML moves to the engine's ``data-ai-*`` names on ``-u``."""
from pathlib import Path

_SESSION = Path(__file__).resolve().parents[1] / 'common' / 'models' / 'secretary_session.py'


def test_session_renames_its_messages():
    src = _SESSION.read_text(encoding='utf-8')
    body = src.split('    def init(self):', 1)[1].split('\n    def ', 1)[0]
    assert "rename_stored_markup(self.env.cr, self._table, 'messages')" in body
