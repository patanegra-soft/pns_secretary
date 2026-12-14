# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""Each Android app updates from its own file, picked by the key it carries."""
import sys
from pathlib import Path

from _android import android

_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT / 'common'))


def test_install_link_carries_the_key_only_when_asked():
    from utils.base_host import app_install_url

    assert app_install_url('https://odoo.example.com/web') == (
        'https://odoo.example.com/secretary/android/app.apk'
    )
    assert app_install_url('https://odoo.example.com', 'acme') == (
        'https://odoo.example.com/secretary/android/app.apk?key=acme'
    )
    assert app_install_url('', 'acme') == '/secretary/android/app.apk?key=acme'


def test_an_unknown_key_gets_nothing_not_the_generic_app():
    page = (_ROOT / 'common' / 'controllers' / 'secretary.py').read_text(
        encoding='utf-8',
    )
    apk_route = page.split('def android_apk')[1].split('@http.route')[0]
    version_route = page.split('def android_version')[1].split('@http.route')[0]
    for route in (apk_route, version_route):
        assert '_android_apk(key)' in route
        assert 'Response(status=404)' in route
    phone = (_ROOT / 'common' / 'models' / 'secretary_phone.py').read_text(
        encoding='utf-8',
    )
    lookup = phone.split('def _secretary_apk(')[1].split('def ')[0]
    assert ".get((key or '').strip() or APK_KEY)" in lookup


@android
def test_the_shell_asks_for_its_own_key():
    shell = (
        _ROOT / 'android' / 'app' / 'src' / 'main' / 'java'
        / 'com' / 'patanegra' / 'pns_secretary_app' / 'NativeUpdate.kt'
    ).read_text(encoding='utf-8')
    assert 'fun apkKey(): String = BuildConfig.APK_KEY' in shell
    assert '/secretary/android/app.apk?key=" + BuildConfig.APK_KEY' in shell
    gradle = (_ROOT / 'android' / 'app' / 'build.gradle.kts').read_text(
        encoding='utf-8',
    )
    assert 'create("generic")' in gradle
    assert 'create("branded")' in gradle
    assert '"\\"secretary\\""' in gradle
    js = (
        _ROOT / 'common' / 'static' / 'src' / 'app' / 'js' / 'app.js'
    ).read_text(encoding='utf-8')
    check = js.split('function checkAppUpdate')[1].split('function shownPwa')[0]
    assert 'shellApkKey()' in check
    seen = js.split('function notePhone')[1].split('function offerAppUpdate')[0]
    assert 'apk_key: shellApkKey()' in seen
