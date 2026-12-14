# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""How the floating button opens: a fan, or a plain list.

The value stored is the key, never the word on screen. «Abanico» is a
translation of `fan`; the phone compares against `fan`, so the day somebody
improves the Spanish nothing in the app notices.

One tuple holds which layouts exist. The Selection on the user and the
guard that reads it both come off it, so adding a third one is one line
and not three that drift.

This is a person, not an instance: another phone, the same user, the same
shape. Empty means the list.
"""

#: Key, and the English the catalogs translate. The key never is.
#: «Plain list» and not «List»: the walkie already says «List» for the
#: third thing you can do to a record, and one msgid cannot hold two
#: different Spanish words.
LAYOUTS = (
    ('fan', 'Fan'),
    ('flat', 'Plain list'),
)

DEFAULT_LAYOUT = 'flat'


def layout_keys():
    return tuple(key for key, _label in LAYOUTS)


def normalize_layout(raw):
    """A layout this app really has. Anything else is the default.

    The field can be empty, and a value nobody wrote code for would leave
    the button painting nothing at all.
    """
    key = (raw or '').strip().lower()
    return key if key in layout_keys() else DEFAULT_LAYOUT


def read_layout(user):
    """What this person chose, ready for the phone."""
    if not user:
        return DEFAULT_LAYOUT
    try:
        raw = user.sudo().secretary_fab_layout
    except Exception:
        return DEFAULT_LAYOUT
    return normalize_layout(raw)
