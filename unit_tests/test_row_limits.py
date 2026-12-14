# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""The four caps live in settings. Missing settings keep the defaults."""
from common.utils.row_limits import DEFAULT_CHOICES, limit_of


class _Params(object):
    def __init__(self, values):
        self.values = values

    def sudo(self):
        return self

    def get_param(self, key):
        return self.values.get(key)


class _Env(dict):
    def __getitem__(self, key):
        if key == 'ir.config_parameter':
            return self.params
        raise KeyError(key)


def test_no_settings_keeps_the_default():
    assert limit_of({}, 'choices') == DEFAULT_CHOICES


def test_unlimited_is_no_cap():
    env = _Env()
    env.params = _Params({'pns_secretary.choices_unlimited': '1'})
    assert limit_of(env, 'choices') is None


def test_a_stored_number_is_the_cap():
    env = _Env()
    env.params = _Params({'pns_secretary.list_max': '80'})
    assert limit_of(env, 'list') == 80
