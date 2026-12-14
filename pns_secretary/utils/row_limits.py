# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""How many rows the walkie will show. Settings, with these defaults.

None from :func:`limit_of` means the instance asked for no limit.
A test double with no settings keeps the default.
"""

DEFAULT_CHOICES = 20
DEFAULT_OPTIONS = 40
DEFAULT_LIST = 100
DEFAULT_FOLD = 1

_SPEC = {
    'choices': (
        'pns_secretary.choices_max',
        'pns_secretary.choices_unlimited',
        DEFAULT_CHOICES,
    ),
    'options': (
        'pns_secretary.options_max',
        'pns_secretary.options_unlimited',
        DEFAULT_OPTIONS,
    ),
    'list': (
        'pns_secretary.list_max',
        'pns_secretary.list_unlimited',
        DEFAULT_LIST,
    ),
    'fold': (
        'pns_secretary.fold_at',
        'pns_secretary.fold_unlimited',
        DEFAULT_FOLD,
    ),
}

_YES = ('1', 'true', 'yes')


def _on(raw):
    return str(raw or '').strip().lower() in _YES


def limit_of(env, which):
    """A positive cap, or None when this one is unlimited.

    ``which`` is ``choices``, ``options``, ``list`` or ``fold``.
    """
    key, flag, default = _SPEC[which]
    try:
        params = env['ir.config_parameter'].sudo()
        get = params.get_param
    except Exception:
        return default
    if _on(get(flag)):
        return None
    try:
        number = int(get(key))
    except (TypeError, ValueError):
        return default
    if number < 1:
        return default
    return number


def read_limits(env):
    """The four caps as stored, for the settings form."""
    out = {}
    for which, (key, flag, default) in _SPEC.items():
        try:
            params = env['ir.config_parameter'].sudo()
            get = params.get_param
            unlimited = _on(get(flag))
            try:
                number = int(get(key))
            except (TypeError, ValueError):
                number = default
            if number < 1:
                number = default
        except Exception:
            unlimited = False
            number = default
        out[which] = {'max': number, 'unlimited': unlimited}
    return out


def write_limits(env, values):
    """``values`` is ``{which: {'max': int, 'unlimited': bool}}``."""
    params = env['ir.config_parameter'].sudo()
    for which, (key, flag, default) in _SPEC.items():
        given = values.get(which) or {}
        try:
            number = int(given.get('max'))
        except (TypeError, ValueError):
            number = default
        if number < 1:
            number = default
        params.set_param(key, str(number))
        params.set_param(flag, '1' if given.get('unlimited') else '0')
