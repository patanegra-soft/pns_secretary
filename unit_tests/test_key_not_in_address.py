# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""The MCP key travels in a header or the body. An address ends up in logs."""
import importlib.util
import re
import types
from pathlib import Path
from unittest import mock

_ROOT = Path(__file__).resolve().parents[1]


def _auth():
    odoo = types.ModuleType('odoo')
    odoo._ = lambda text: text
    odoo.SUPERUSER_ID = 1
    exceptions = types.ModuleType('odoo.exceptions')
    exceptions.AccessError = type('AccessError', (Exception,), {})
    http = types.ModuleType('odoo.http')
    http.request = None
    with mock.patch.dict('sys.modules', {
        'odoo': odoo, 'odoo.exceptions': exceptions, 'odoo.http': http,
    }):
        spec = importlib.util.spec_from_file_location(
            'secretary_auth_under_test', _ROOT / 'common' / 'utils' / 'auth.py',
        )
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    return mod


def _req(headers=None, args=None):
    return types.SimpleNamespace(httprequest=types.SimpleNamespace(
        headers=headers or {}, args=args or {},
    ))


def test_a_key_in_the_address_is_not_read():
    auth = _auth()
    assert auth.extract_api_key(_req(args={'api_key': 'k-address'})) is None
    assert auth.extract_api_key(
        _req(args={'api_key': 'k-address'}), payload={'api_key': 'k-body'},
    ) == 'k-body'
    assert auth.extract_api_key(_req(headers={'X-Mcp-Token': 'k-head'})) == 'k-head'
    assert auth.extract_api_key(
        _req(headers={'Authorization': 'Bearer k-bearer'}),
    ) == 'k-bearer'


def test_the_phone_never_writes_the_key_into_an_address():
    for name in ('js/app.js', 'sw.js'):
        js = (_ROOT / 'common' / 'static' / 'src' / 'app' / name).read_text(
            encoding='utf-8',
        )
        assert not re.search(r'[?&]api_key=', js), name
    door = (_ROOT / 'common' / 'controllers' / 'secretary.py').read_text(
        encoding='utf-8',
    )
    assert not re.search(r'[?&]api_key=', door)
