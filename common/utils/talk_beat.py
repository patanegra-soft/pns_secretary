# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""How long one pulse of the talk witness lasts.

The stripe and the corner dot share this. Decimals are allowed. Empty,
zero or a negative number is the factory beat, not a freeze.
"""

import math

ICP_TALK_BEAT = 'pns_secretary.talk_beat_seconds'
DEFAULT_TALK_BEAT = 0.75


def _number(raw):
    if raw in (None, False, ''):
        return None
    try:
        number = float(str(raw).strip().replace(',', '.'))
    except (TypeError, ValueError):
        return None
    if not math.isfinite(number) or number <= 0:
        return None
    return number


def talk_beat_from_setting(raw):
    """What Settings wrote. Empty, zero or junk is the factory beat."""
    number = _number(raw)
    if number is None:
        return DEFAULT_TALK_BEAT
    return number


def talk_beat_seconds(env):
    """Seconds for one talk-witness pulse. Always a positive float."""
    if env is None:
        return DEFAULT_TALK_BEAT
    try:
        params = env['ir.config_parameter'].sudo()
        raw = params.get_param(ICP_TALK_BEAT)
    except Exception:
        return DEFAULT_TALK_BEAT
    return talk_beat_from_setting(raw)
