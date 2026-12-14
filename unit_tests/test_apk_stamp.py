# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""The download carries this Odoo's origin, and the APK stays the same APK."""
import io
import sys
import zipfile
from pathlib import Path

from _android import android

_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT / 'common'))

_APK = _ROOT / 'common' / 'static' / 'android' / 'pns_secretary.apk'


def origin_from_apk(data):
    """What ApkStamp.kt reads on the phone."""
    from utils.apk_stamp import ORIGIN_ID, _pairs, _signing_block

    found = _signing_block(data)
    if not found:
        return ''
    for pair_id, value in _pairs(data, found[0], found[1]) or []:
        if pair_id == ORIGIN_ID:
            return value.decode('utf-8', 'replace')
    return ''


@android
def test_stamp_round_trip_keeps_the_zip_and_the_version():
    from utils.apk_stamp import stamp_origin
    from utils.apk_version import version_code_from_apk

    if not _APK.is_file():
        return
    data = _APK.read_bytes()
    assert origin_from_apk(data) == ''
    once = stamp_origin(data, 'https://odoo.example.com')
    assert origin_from_apk(once) == 'https://odoo.example.com'
    twice = stamp_origin(once, 'https://other.example.com')
    assert origin_from_apk(twice) == 'https://other.example.com'
    with zipfile.ZipFile(io.BytesIO(twice)) as bundle:
        assert bundle.testzip() is None
    stamped = _ROOT / 'unit_tests' / '_stamped.apk'
    try:
        stamped.write_bytes(twice)
        assert version_code_from_apk(stamped) == version_code_from_apk(_APK)
    finally:
        stamped.unlink()


@android
def test_nothing_to_stamp_leaves_the_file_alone():
    from utils.apk_stamp import stamp_origin

    assert stamp_origin(b'not an apk', 'https://odoo.example.com') == b'not an apk'
    if _APK.is_file():
        data = _APK.read_bytes()
        assert stamp_origin(data, '') == data


@android
def test_the_download_is_stamped_and_the_app_reads_it():
    page = (_ROOT / 'common' / 'controllers' / 'secretary.py').read_text(
        encoding='utf-8',
    )
    route = page.split('def android_apk')[1].split('@http.route')[0]
    assert 'stamp_origin(data, origin_from_base_url(base))' in route
    base_url = (
        _ROOT / 'android' / 'app' / 'src' / 'main' / 'java'
        / 'com' / 'patanegra' / 'pns_secretary_app' / 'BaseUrl.kt'
    ).read_text(encoding='utf-8')
    assert 'normalize(ApkStamp.origin(context))' in base_url
    stamp_kt = (
        _ROOT / 'android' / 'app' / 'src' / 'main' / 'java'
        / 'com' / 'patanegra' / 'pns_secretary_app' / 'ApkStamp.kt'
    ).read_text(encoding='utf-8')
    stamp_py = (_ROOT / 'common' / 'utils' / 'apk_stamp.py').read_text(
        encoding='utf-8',
    )
    assert 'ORIGIN_ID = 0x504E5331' in stamp_kt
    assert 'ORIGIN_ID = 0x504E5331' in stamp_py
