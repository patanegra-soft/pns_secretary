# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""The push address comes from the phone. Odoo only posts to the public internet."""
import importlib.util
import sys
import types
from pathlib import Path

from _pack import engine_file

_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT / 'common'))

from utils.web_push import endpoint_refused  # noqa: E402

_WP = (_ROOT / 'common' / 'utils' / 'web_push.py').read_text(encoding='utf-8')
_SUB = (
    _ROOT / 'common' / 'models' / 'secretary_push_subscription.py'
).read_text(encoding='utf-8')


def _with_engine_filter():
    """The engine's own fetch_url filter, under the name Odoo gives it."""
    path = engine_file('common/utils/fetch_url_safe.py')
    spec = importlib.util.spec_from_file_location('fetch_url_safe', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    for name in (
        'odoo', 'odoo.addons', 'odoo.addons.pns_ai_mcp',
        'odoo.addons.pns_ai_mcp.utils',
    ):
        sys.modules.setdefault(name, types.ModuleType(name))
    sys.modules['odoo.addons.pns_ai_mcp.utils.fetch_url_safe'] = mod


def test_a_push_address_that_is_not_https_is_refused():
    assert endpoint_refused('http://push.example.com/send/1')
    assert endpoint_refused('ftp://push.example.com/send/1')
    assert endpoint_refused('')
    assert endpoint_refused(None)


def test_a_push_address_inside_the_network_is_refused():
    _with_engine_filter()
    for url in (
        'https://127.0.0.1/send/1',
        'https://10.1.2.3/send/1',
        'https://192.168.1.10/send/1',
        'https://169.254.169.254/latest/meta-data',
        'https://[::1]/send/1',
    ):
        assert endpoint_refused(url), url
    assert endpoint_refused('https://8.8.8.8/send/1') == ''


def test_it_is_checked_when_stored_and_when_sent_and_never_redirected():
    remember = _SUB.split('def remember(')[1]
    assert remember.index('endpoint_refused(endpoint)') < remember.index('.create(')
    send = _WP.split('def send_web_push')[1].split('def _send_with_cryptography')[0]
    assert send.index('endpoint_refused(endpoint)') < send.index('_send_with_cryptography(')
    post = _WP.split('def _send_with_cryptography')[1].split('class PushGone')[0]
    assert 'request_public_http(' in post
    assert 'max_redirects=0' in post
    assert 'requests.post' not in _WP
    assert 'pywebpush' not in _WP
