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
    """Link to copy. The app file, and nothing else. No key is the generic app."""
    origin = origin_from_base_url(base)
    path = APK_PATH
    key = (key or '').strip()
    if key:
        path += '?key=' + quote(key, safe='')
    if not origin:
        return path
    return origin + path
