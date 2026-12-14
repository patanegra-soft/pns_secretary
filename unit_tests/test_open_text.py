# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""Open text is stored in capitals. A day is shown in the active language."""
from datetime import date


class _Params:
    def __init__(self, raw):
        self.raw = raw

    def sudo(self):
        return self

    def get_param(self, key):
        return self.raw


class _Lang:
    date_format = '%d-%m-%Y'
    time_format = '%H:%M:%S'

    def sudo(self):
        return self

    def _lang_get(self, code):
        return self


class _Env(dict):
    def __init__(self, raw, lang='es_ES'):
        super().__init__()
        self.raw = raw
        self.context = {'lang': lang}
        self.user = type('U', (), {'lang': lang})()
        self['ir.config_parameter'] = _Params(raw)
        self['res.lang'] = _Lang()


def _mod():
    import importlib.util
    from pathlib import Path

    path = (
        Path(__file__).resolve().parents[1] / 'common' / 'utils' / 'open_text.py'
    )
    spec = importlib.util.spec_from_file_location('open_text', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_an_empty_setting_stores_open_text_in_capitals():
    mod = _mod()
    env = _Env(None)
    assert mod.shout_on(env) is True
    assert mod.shout(env, 'Ascensor parado') == 'ASCENSOR PARADO'
    assert mod.shout(env, '12') == '12'


def test_switching_it_off_keeps_the_case_that_was_said():
    mod = _mod()
    env = _Env('False')
    assert mod.shout_on(env) is False
    assert mod.shout(env, 'Ascensor parado') == 'Ascensor parado'


def test_a_day_uses_the_active_language_and_words_are_shouted():
    mod = _mod()
    env = _Env('True', lang='it_IT')
    assert mod.paint_when(env, '2026-08-15') == '15-08-2026'
    assert mod.paint_when(env, '2026-08-15 09:05:00', 'datetime') == (
        '15-08-2026 09:05:00'
    )
    assert mod.paint_when(env, 'quince de agosto') == 'QUINCE DE AGOSTO'
    stored, shown = mod.store_open(env, 'date', '2026-08-15')
    assert stored == '2026-08-15'
    assert shown == '15-08-2026'
    stored, shown = mod.store_open(env, 'char', 'Aviso norte')
    assert stored == shown == 'AVISO NORTE'
    # The language above is Italian on purpose. The dashes come from the
    # format on the language, not from a country written in this test.
    assert env.context['lang'] == 'it_IT'
    assert date(2026, 8, 15).strftime(_Lang.date_format) == '15-08-2026'
