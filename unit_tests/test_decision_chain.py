# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""Secretary never picks a decision provider by its protocol."""

from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]


def _read(rel):
    return (_ROOT / rel).read_text(encoding='utf-8')


def test_secretary_does_not_pick_the_decision_provider_by_protocol():
    for rel in ('common/controllers/secretary.py',):
        source = _read(rel)
        assert "('protocol'" not in source
        assert '_decision_model_name' not in source
