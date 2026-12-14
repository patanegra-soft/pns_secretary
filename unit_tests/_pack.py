# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""The addon that seeds the walkie scripts, when one sits next to this repo.

Secretary seeds no script: the module that brings them does. A test that
reads that seed finds it next to this repo by the file it ships, never by
its name, and is skipped where there is none (a published copy of
Secretary alone).
"""
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
_SEED = Path('common') / 'data' / 'secretary_script_seed.xml'


def _find_pack():
    for folder in sorted(ROOT.parent.iterdir()):
        if folder != ROOT and (folder / _SEED).is_file():
            return folder
    return None


PACK = _find_pack()
SEED_PATH = PACK / _SEED if PACK else None

needs_pack = pytest.mark.skipif(
    SEED_PATH is None, reason='No addon next to this repo seeds the walkie scripts',
)


def pack_seed():
    """The seed text. Skips the test where no addon next to this one ships it."""
    if SEED_PATH is None:
        pytest.skip('No addon next to this repo seeds the walkie scripts')
    return SEED_PATH.read_text(encoding='utf-8')


def pack_text(relative):
    """A file of that addon, or nothing where there is no such addon or file."""
    if PACK is None or not (PACK / relative).is_file():
        return ''
    return (PACK / relative).read_text(encoding='utf-8')


ENGINE = ROOT.parent / 'pns_ai_mcp'


def engine_file(relative):
    """A file of the engine. Skips the test where the engine is not next to this repo."""
    path = ENGINE / relative
    if not path.is_file():
        pytest.skip('pns_ai_mcp is not next to this repo')
    return path


def pack_files(pattern):
    """Files of that addon matching ``pattern``. None where there is no addon."""
    return sorted(PACK.glob(pattern)) if PACK else []
