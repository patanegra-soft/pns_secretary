# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""Geo is a service: Secretary uses it when it is installed and never asks for it."""
import ast
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]


def test_secretary_does_not_depend_on_geo():
    for stack in ('owl1', 'owl2', 'owl3'):
        path = _ROOT / 'stacks' / stack / 'pns_secretary' / '__manifest__.py'
        info = ast.literal_eval(path.read_text(encoding='utf-8'))
        assert 'pns_geo' not in info['depends']


def test_no_code_imports_geo():
    for path in (_ROOT / 'common').rglob('*.py'):
        assert 'odoo.addons.pns_geo' not in path.read_text(encoding='utf-8'), path


def test_the_photo_city_asks_geo_only_when_it_is_there():
    source = (_ROOT / 'common' / 'models' / 'secretary_scan_batch.py').read_text(encoding='utf-8')
    ensure = source.split('    def _ensure_where(')[1].split('\n    def ')[0]
    write = source.split('    def _write_where(')[1].split('\n    def ')[0]
    assert "'geo.service' not in self.env" in ensure
    assert "'geo.service' not in self.env" in write
    assert "Geo.reverse_postal_city(" in write
