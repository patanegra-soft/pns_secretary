# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""Each phone reports the shell it is running. The row is updated, not logged."""
from pathlib import Path

from _android import android, kotlin

_ROOT = Path(__file__).resolve().parents[1]
_MODEL = (
    _ROOT / 'common' / 'models' / 'secretary_phone.py'
).read_text(encoding='utf-8')
_JS = (
    _ROOT / 'common' / 'static' / 'src' / 'app' / 'js' / 'app.js'
).read_text(encoding='utf-8')
_DOOR = (
    _ROOT / 'common' / 'controllers' / 'secretary.py'
).read_text(encoding='utf-8')
_KT = kotlin('NativeUpdate.kt')
_VIEW = (
    _ROOT / 'common' / 'views' / 'secretary_phone_views.xml'
).read_text(encoding='utf-8')


def test_a_phone_is_a_row_on_the_user_not_a_field_of_the_user():
    assert "_name = 'secretary.phone'" in _MODEL
    assert "unique(user_id, device_key)" in _MODEL
    assert 'def note(' in _MODEL
    users = (
        _ROOT / 'common' / 'models' / 'res_users.py'
    ).read_text(encoding='utf-8')
    assert 'menu_ai_knowledge' not in _VIEW
    assert 'menu_secretary_phones' not in _VIEW
    assert 'view_users_form' not in _VIEW
    assert 'secretary_phone_ids' not in users
    assert 'def _drop_user_form_page' in _MODEL
    assert 'def _drop_knowledge_menu' in _MODEL
    settings = (
        _ROOT / 'common' / 'models' / 'res_config_settings.py'
    ).read_text(encoding='utf-8')
    assert 'def action_open_secretary_phones' in settings


def test_behind_is_either_the_apk_or_the_pwa():
    body = _MODEL.split('def _compute_behind')[1].split('\n    def ')[0]
    assert 'version_name_from_apk' in _MODEL
    assert 'def _pwa_label' in _MODEL
    assert 'page_behind or package_behind' in body
    assert 'def _pwa_label' in _MODEL
    assert 'version_name_from_apk' in _MODEL
    assert 'def _search_behind' in _MODEL
    assert 'search_default_behind' not in _VIEW
    assert 'name="apk_label"' in _VIEW
    assert 'name="pwa"' in _VIEW
    assert 'name="apk"' not in _VIEW.split('apk_label')[0]


@android
def test_the_walkie_reports_the_shell_it_is_running_on_open():
    check = _JS.split('function checkAppUpdate')[1].split('function offerAppUpdate')[0]
    assert 'notePhone(' in check
    note = _JS.split('function notePhone')[1].split('\n    function ')[0]
    assert "'/secretary/phone/seen'" in note
    code = _JS.split('function shellVersionCode')[1].split('\n    function ')[0]
    assert 'app.versionCode' in code
    assert '__secretaryVersionCode' in code
    name = _JS.split('function shellVersionName')[1].split('\n    function ')[0]
    assert 'app.versionName' in name
    assert 'apk_name:' in note
    assert 'fun versionName' in _KT
    assert 'deviceNow()' in note
    device = _JS.split('function deviceNow')[1].split('\n    function ')[0]
    assert 'app.deviceId' in device
    assert 'secretary_device' in device
    assert '/secretary/phone/seen' in _DOOR
    assert 'fun deviceId' in _KT
    assert 'ANDROID_ID' in _KT
    assert 'fun deviceModel' in _KT
