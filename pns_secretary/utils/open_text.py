# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""Open text is stored in capitals when the module asks for it.

A voice note, a name, a script answer and any other free text. A real
date stays a date: the card shows it in the active language's format.
Words that did not become a day are open text and follow the same flag.
An empty setting is on. What was already stored is left as it was.
"""

from datetime import datetime

ICP_UPPERCASE = 'pns_secretary.uppercase_text'
_OFF = ('0', 'false', 'no', 'off')


def shout_on(env):
    """True unless this instance turned capitals off.

    No environment means a caller that is not the module (a unit test
    folding a sentence). That is not the setting, so it stays as said.
    """
    if env is None:
        return False
    try:
        raw = env['ir.config_parameter'].sudo().get_param(ICP_UPPERCASE)
    except Exception:
        return False
    if raw in (None, False, ''):
        return True
    return str(raw).strip().lower() not in _OFF


def shout(env, text):
    """The letters in capitals. Numbers and signs stay."""
    text = '' if text is None else str(text)
    if not text or not shout_on(env):
        return text
    return text.upper()


def _lang(env):
    if env is None:
        return None
    code = ''
    try:
        ctx = getattr(env, 'context', None) or {}
        code = (ctx.get('lang') or '').strip()
    except Exception:
        code = ''
    if not code:
        try:
            code = (env.user.lang or '').strip()
        except Exception:
            code = ''
    if not code:
        return None
    try:
        return env['res.lang'].sudo()._lang_get(code)
    except Exception:
        return None


def _iso_day(text):
    try:
        return datetime.strptime(text[:10], '%Y-%m-%d')
    except (TypeError, ValueError):
        return None


def paint_when(env, raw, kind='date'):
    """A day in the active language. Words that are not a day are shouted."""
    text = '' if raw is None else str(raw).strip()
    if not text:
        return ''
    parsed = _iso_day(text)
    if parsed is None:
        return shout(env, text)
    lang = _lang(env)
    if lang is None:
        return text
    fmt = (getattr(lang, 'date_format', None) or '').strip() or '%Y-%m-%d'
    try:
        painted = parsed.strftime(fmt)
    except Exception:
        return text
    clock = text[11:19] if len(text) >= 16 else ''
    if kind != 'datetime' or not clock:
        return painted
    tfmt = (getattr(lang, 'time_format', None) or '').strip()
    if not tfmt:
        return painted + ' ' + clock[:5]
    try:
        tick = datetime.strptime(clock, '%H:%M:%S')
    except ValueError:
        return painted + ' ' + clock[:5]
    try:
        return painted + ' ' + tick.strftime(tfmt)
    except Exception:
        return painted + ' ' + clock[:5]


def store_open(env, kind, said):
    """What is kept, and what the card shows.

    A day is kept as ISO and shown in the language format. Free text is
    kept and shown in capitals when the flag is on.
    """
    text = '' if said is None else str(said)
    if kind in ('date', 'datetime'):
        shown = paint_when(env, text, kind)
        if _iso_day(text.strip()):
            return text, shown
        return shown, shown
    if kind in ('char', 'text', 'html'):
        shown = shout(env, text)
        return shown, shown
    return text, text
