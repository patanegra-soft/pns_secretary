# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2025-2026 Patanegra Soft <https://patanegra.com>
"""Walkie cue files. On/off lives on the user, not in Odoo Settings."""

import mimetypes
import os

# Drawer toggles. Activation is gone: the mp3 is the Android notice only.
CUE_KEYS = ('down', 'up', 'ready', 'note')
NOTIFICATION_SOUND_NAME = 'notification.mp3'


def notification_sound_url(version):
    return '/secretary/sounds/%s?v=%s' % (
        NOTIFICATION_SOUND_NAME, int(version or 1),
    )


def normalize_sounds(raw):
    """Which cues are on. A key that is not there is on."""
    data = raw if isinstance(raw, dict) else {}
    return {key: data.get(key) is not False for key in CUE_KEYS}


def _sounds_dir():
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(here, 'static', 'src', 'app', 'sounds')


def resolve_sound_file(name):
    if not name or name != os.path.basename(name):
        return None
    if '/' in name or '\\' in name or name in ('.', '..'):
        return None
    path = os.path.join(_sounds_dir(), name)
    if not os.path.isfile(path):
        return None
    return path


def sound_mimetype(name):
    """What the file is, read off the file. Nothing listed by hand.

    A wav served as ``audio/mpeg`` is refused by some WebViews, and the cue
    that does not sound is read as a broken app rather than a wrong header.
    """
    guessed, _encoding = mimetypes.guess_type(name or '')
    return guessed or 'application/octet-stream'
