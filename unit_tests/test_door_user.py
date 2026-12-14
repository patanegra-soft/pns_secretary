# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
from pathlib import Path
import sys
from types import SimpleNamespace

_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT / 'common'))

from utils.door_user import door_user_payload  # noqa: E402


def test_door_user_omits_empty_fields():
    assert door_user_payload(None) == {}
    assert door_user_payload(SimpleNamespace(name='', email='')) == {}
    assert door_user_payload(SimpleNamespace(name='  ', email=None)) == {}
    assert door_user_payload(SimpleNamespace(name='Ana Ruiz', email='')) == {
        'user_name': 'Ana Ruiz',
    }
    assert door_user_payload(
        SimpleNamespace(name='Ana Ruiz', email='ana@example.com'),
    ) == {
        'user_name': 'Ana Ruiz',
        'user_email': 'ana@example.com',
    }


def test_drawer_shows_user_and_email_from_door():
    html = (
        _ROOT / 'common' / 'static' / 'src' / 'app' / 'index.html'
    ).read_text(encoding='utf-8')
    drawer = html.split('id="drawer"', 1)[1].split('id="drawer-backdrop"', 1)[0]
    assert 'id="drawer-user"' in drawer
    assert 'id="drawer-email"' in drawer
    assert 'id="drawer-user-value"' in drawer
    assert 'id="drawer-email-value"' in drawer
    js = (
        _ROOT / 'common' / 'static' / 'src' / 'app' / 'js' / 'app.js'
    ).read_text(encoding='utf-8')
    assert 'function paintWho' in js
    assert 'paintWho(data)' in js
    assert 'paintWho(branding)' in js
    assert 'paintWho({})' in js
    ctrl = (
        _ROOT / 'common' / 'controllers' / 'secretary.py'
    ).read_text(encoding='utf-8')
    assert 'door_user_payload' in ctrl
    session = ctrl.split('def session_get')[1].split('def turn')[0]
    assert 'door_user_payload(env.user)' in session
    brand = ctrl.split('def pwa_branding')[1].split('def pwa_manifest')[0]
    assert 'door_user_payload(user)' in brand
    ui = (_ROOT / 'common' / 'utils' / 'pwa_ui.py').read_text(encoding='utf-8')
    assert "_('User')" in ui
    assert "_('Email')" in ui
    assert "Secretary" not in door_user_payload(
        SimpleNamespace(name='Ana Ruiz', email='ana@example.com'),
    ).values()
