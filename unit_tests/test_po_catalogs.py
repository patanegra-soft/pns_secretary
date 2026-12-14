# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""Catalog layout: one blank line between entries, none inside one.

Odoo 14 reads every entry's module from its ``#. module:`` line; an entry
without it stops the registry from loading, not just that msgid.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[1]
_CATALOGS = sorted(_ROOT.glob('stacks/*/pns_secretary/i18n/*.po'))
_MODULE_LINE = re.compile(r'^#\. modules?: \w+', re.M)


def _text(path):
    return path.read_text(encoding='utf-8').replace('\r\n', '\n')


@pytest.mark.parametrize('path', _CATALOGS, ids=lambda p: p.parent.parent.parent.name)
def test_no_blank_line_inside_an_entry(path):
    text = _text(path)
    assert not re.search(r'^#[^\n]*\n\n', text, re.M)
    assert '\n\n\n' not in text


@pytest.mark.parametrize('path', _CATALOGS, ids=lambda p: p.parent.parent.parent.name)
def test_every_entry_names_its_module(path):
    entries = [b for b in _text(path).split('\n\n') if re.search(r'^msgid "', b, re.M)][1:]
    assert entries
    missing = [e.splitlines()[-2] for e in entries if not _MODULE_LINE.search(e)]
    assert not missing, missing
