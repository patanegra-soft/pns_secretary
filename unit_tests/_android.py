# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""The Android shell, when this copy of the module ships it.

The published module is the PWA alone: ``android/`` and the APK stay out
(``publish.exclude``). A test that reads them carries ``@android`` and is
skipped there; the PWA tests next to it still run.
"""
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SHELL = ROOT / 'android' / 'app' / 'src' / 'main' / 'java' / 'com' / 'patanegra' / 'pns_secretary_app'
APK = ROOT / 'common' / 'static' / 'android' / 'pns_secretary.apk'
SHIPPED = (ROOT / 'android').is_dir() and APK.is_file()

android = pytest.mark.skipif(not SHIPPED, reason='This copy ships the PWA without the Android shell')


def kotlin(name):
    """A shell source file, or nothing where the shell is not shipped."""
    return (SHELL / name).read_text(encoding='utf-8') if SHIPPED else ''
