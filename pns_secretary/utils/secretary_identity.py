# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2025-2026 Patanegra Soft <https://patanegra.com>
"""Host identity for the Secretary inference agent.

Chat identity is who the walkie says it is. It is not the PWA name on
the phone. Empty = module name (``Secretary``). Greeting voice lives
in ``self_secretary``, not here.
"""
from datetime import date

SECRETARY_AGENT_CODE = 'pns_secretary'
SECRETARY_DOOR = 'secretary'
ICP_IDENTITY = 'pns_secretary.identity'
MODULE_NAME = 'Secretary'

VENDOR_NAME = 'PATANEGRA Soft'
VENDOR_PLACE = 'Seville (Spain)'
VENDOR_SINCE = 1996
VENDOR_URL = 'https://www.patanegra.com'


def read_identity_name(env):
    """Configured identity, or empty."""
    if env is None:
        return ''
    try:
        raw = env['ir.config_parameter'].sudo().get_param(ICP_IDENTITY)
    except Exception:
        return ''
    return (raw or '').strip()


def display_product_name(env=None):
    """Identity from Settings, or the module name. Do not translate this."""
    return read_identity_name(env) or MODULE_NAME


def secretary_host_identity_registry(env=None):
    """``agent.code`` → vendor + the same product name the PWA shows."""
    return {
        SECRETARY_AGENT_CODE: {
            'product_name': display_product_name(env),
            'vendor': VENDOR_NAME,
            'vendor_place': VENDOR_PLACE,
            'vendor_years': '%s–%s' % (VENDOR_SINCE, date.today().year),
            'vendor_url': VENDOR_URL,
        },
    }
