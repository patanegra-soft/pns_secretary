# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2025-2026 Patanegra Soft <https://patanegra.com>
"""Door user card for the walkie drawer. Only fields that exist on the user."""


def door_user_payload(user):
    """Name and email from the door user. Omit a key when the field is empty."""
    if not user:
        return {}
    payload = {}
    name = (getattr(user, 'name', None) or '').strip()
    email = (getattr(user, 'email', None) or '').strip()
    if name:
        payload['user_name'] = name
    if email:
        payload['user_email'] = email
    payload.update(door_flavour_payload(user))
    payload.update(door_prefs_payload(user))
    return payload


def door_flavour_payload(user):
    """Which side of the walkie this user is on, and whether they may switch.

    Both travel: the phone paints the badge from the first, and knows from
    the second whether the tap does anything. The tap is answered by the
    server all the same — a badge is not a lock.
    """
    if not user:
        return {}
    try:
        return {
            'flavour': user.secretary_flavour_now(),
            'ai_allowed': user._secretary_may_use_ai(),
        }
    except Exception:
        # An older instance where the field is not there yet.
        return {}


def door_prefs_payload(user):
    """How the floating button opens, and which cues are on.

    Empty on the user is the list, and every sound on. The phone does not
    keep this in the browser: another device finds the same choice.
    """
    if not user or not hasattr(user, 'secretary_prefs_now'):
        return {}
    try:
        return user.secretary_prefs_now()
    except Exception:
        return {}
