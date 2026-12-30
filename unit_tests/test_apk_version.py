# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""The update check reads the APK, not the Odoo module version."""
import sys
from pathlib import Path

from _android import android

_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT / 'common'))


@android
def test_the_published_apk_has_a_version_code():
    from utils.apk_version import version_code_from_apk

    apk = _ROOT / 'common' / 'static' / 'android' / 'pns_secretary.apk'
    if not apk.is_file():
        return
    assert version_code_from_apk(apk) > 0


@android
def test_the_version_route_reads_the_apk():
    src = (_ROOT / 'common' / 'controllers' / 'secretary.py').read_text(encoding='utf-8')
    assert '/secretary/android/version' in src
    assert 'version_code_from_apk' in src
    shell = (
        _ROOT / 'android' / 'app' / 'src' / 'main' / 'java'
        / 'com' / 'patanegra' / 'pns_secretary_app' / 'MainActivity.kt'
    ).read_text(encoding='utf-8')
    assert '__secretaryVersionCode' in shell
    assert 'NativeUpdate' in shell
    assert '__secretaryCheckApp' in shell
    js = (
        _ROOT / 'common' / 'static' / 'src' / 'app' / 'js' / 'app.js'
    ).read_text(encoding='utf-8')
    assert 'function pageToken' in js
    assert 'function pageIsStale' in js
    # The cache is renewed behind an open page. The page itself is asked.
    stale = js.split('function pageIsStale')[1].split('function paintLinkButton')[0]
    assert 'window.__secretaryShell' in stale
    assert 'caches' not in stale
    assert 'onlyText(shownPwa(branding))' in js
    assert 'onlyText(branding.module_version)' not in js
    html = (
        _ROOT / 'common' / 'static' / 'src' / 'app' / 'index.html'
    ).read_text(encoding='utf-8')
    assert "window.__secretaryShell = '{{pwa_ver}}'" in html
    token = js.split('function pageToken')[1].split('function pageIsStale')[0]
    assert 'brand.shell' in token
    assert 'module_version' not in token
    check = js.split('function checkAppUpdate')[1].split('function offerAppUpdate')[0]
    assert 'remoteApk > mine' in check
    assert 'pageIsStale' in check
    assert 'caches' not in check
    update = js.split('async function updateApp')[1].split('function takeInstallEvent')[0]
    assert 'unregister' not in update
    assert 'caches.delete' in update
    assert 'location.reload' in update
    assert 'tellPocket' not in check
    assert "classList.toggle('is-due'" in js
    css = (
        _ROOT / 'common' / 'static' / 'src' / 'app' / 'css' / 'app.css'
    ).read_text(encoding='utf-8')
    assert '#btn-hard-reset.is-due' in css
