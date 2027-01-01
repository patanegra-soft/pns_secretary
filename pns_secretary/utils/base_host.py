# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2025-2026 Patanegra Soft <https://patanegra.com>
"""Pieces of web.base.url, each for what asks for it.

The drawer on the phone shows the host and nothing else. The Android link is
the file. What the app asks for on its first screen is the whole origin,
scheme included: it builds the paths itself.
"""

from urllib.parse import quote, urlsplit

APK_PATH = '/secretary/android/app.apk'

#: The generic app. It carries no address: its first screen asks for the Odoo.
PLAY_URL = (
    'https://play.google.com/store/apps/details'
    '?id=com.patanegra.pns_secretary_app'
)


def host_from_base_url(raw):
    """Host only. Empty in, empty out. Does not invent a hostname."""
    text = (raw or '').strip()
    if not text:
        return ''
    if '://' not in text:
        text = '//' + text.lstrip('/')
    host = urlsplit(text).netloc
    if '@' in host:
        host = host.rsplit('@', 1)[-1]
    return host


def origin_from_base_url(raw):
    """https://host[:port], or empty. No path, no guess."""
    text = (raw or '').strip()
    if '://' not in text:
        return ''
    parts = urlsplit(text)
    if parts.scheme not in ('http', 'https') or not parts.netloc:
        return ''
    return '%s://%s' % (parts.scheme, parts.netloc)


def app_install_url(base, key=''):
    """Link to the APK this Odoo keeps for the phones that already have it.

    Settings links to Google Play. An addon with its own build may still
    call this one.
    """
    origin = origin_from_base_url(base)
    path = APK_PATH
    key = (key or '').strip()
    if key:
        path += '?key=' + quote(key, safe='')
    if not origin:
        return path
    return origin + path
