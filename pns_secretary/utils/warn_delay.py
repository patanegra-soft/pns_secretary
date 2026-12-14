# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""How long the walkie waits before a spoken warning.

The card shows the sentence at once. The voice waits, so it does not
talk over the next phrase. The same wait covers what is still missing
and a card ready to modify or validate. Zero says it at once. A blank
setting is the factory wait, not silence.

``pns_secretary.owed_pause`` is the previous key. It is read only when
the new one is empty, so a saved number is not lost on the rename.
"""

ICP_WARN_DELAY = 'pns_secretary.warn_delay_seconds'
ICP_OWED_PAUSE = 'pns_secretary.owed_pause'
DEFAULT_WARN_DELAY = 10


def _number(raw):
    if raw in (None, False, ''):
        return None
    try:
        number = int(raw)
    except (TypeError, ValueError):
        return None
    if number < 0:
        return None
    return number


def warn_delay_seconds(env):
    """Seconds before a spoken warning. Zero is immediate."""
    if env is None:
        return DEFAULT_WARN_DELAY
    try:
        params = env['ir.config_parameter'].sudo()
        raw = params.get_param(ICP_WARN_DELAY)
        if raw in (None, False, ''):
            raw = params.get_param(ICP_OWED_PAUSE)
    except Exception:
        return DEFAULT_WARN_DELAY
    number = _number(raw)
    if number is None:
        return DEFAULT_WARN_DELAY
    return number
