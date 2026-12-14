# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2025-2026 Patanegra Soft <https://patanegra.com>
"""Uninstall wipes Secretary runtime data. ``-u`` / reinstall does not run this."""

import logging

from odoo import api, SUPERUSER_ID

from .utils.branding import (
    ICP_PWA_ASSET_VERSION,
    ICP_PWA_ICON,
    ICP_PWA_NAME,
)
from .utils.secretary_identity import ICP_IDENTITY

_logger = logging.getLogger(__name__)

_ICP_KEYS = (
    ICP_PWA_NAME,
    ICP_PWA_ICON,
    ICP_PWA_ASSET_VERSION,
    ICP_IDENTITY,
)


def _env_from_hook_args(args):
    from odoo.release import version_info

    if version_info[0] >= 17:
        return args[0]
    cr, _registry = args
    return api.Environment(cr, SUPERUSER_ID, {})


def uninstall_hook(*args):
    """Drop walkie sessions, ICP and factory packs.

    Signature: Odoo 14 ``(cr, registry)`` · Odoo 17+ ``(env,)``.
    A later install reseeds factory defaults. Upgrade (``-u``) never
    calls this.
    """
    env = _env_from_hook_args(args)
    _wipe_runtime_data(env)
    try:
        from odoo.addons.pns_ai_mcp.hooks import (
            uninstall_factory_knowledge_for_module,
        )
        uninstall_factory_knowledge_for_module(env, 'pns_secretary')
    except Exception:
        _logger.warning(
            'Secretary: uninstall factory knowledge failed', exc_info=True,
        )


def _wipe_runtime_data(env):
    if 'secretary.turn.job' in env:
        try:
            rows = env['secretary.turn.job'].sudo().search([])
            n = len(rows)
            if rows:
                rows.unlink()
            _logger.info('Secretary: dropped %s turn job(s) on uninstall', n)
        except Exception:
            _logger.warning(
                'Secretary: turn job wipe on uninstall failed', exc_info=True,
            )
    if 'secretary.push.subscription' in env:
        try:
            rows = env['secretary.push.subscription'].sudo().search([])
            n = len(rows)
            if rows:
                rows.unlink()
            _logger.info('Secretary: dropped %s push row(s) on uninstall', n)
        except Exception:
            _logger.warning(
                'Secretary: push wipe on uninstall failed', exc_info=True,
            )
    if 'secretary.session' in env:
        try:
            rows = env['secretary.session'].sudo().search([])
            n = len(rows)
            if rows:
                rows.unlink()
            _logger.info('Secretary: dropped %s walkie session(s) on uninstall', n)
        except Exception:
            _logger.warning(
                'Secretary: session wipe on uninstall failed', exc_info=True,
            )
    if 'ir.config_parameter' not in env:
        return
    try:
        ICP = env['ir.config_parameter'].sudo()
        rows = ICP.search([
            '|',
            ('key', 'in', _ICP_KEYS),
            ('key', '=like', 'pns_secretary.%'),
        ])
        if rows:
            rows.unlink()
            _logger.info('Secretary: dropped %s ICP key(s) on uninstall', len(rows))
    except Exception:
        _logger.warning(
            'Secretary: ICP wipe on uninstall failed', exc_info=True,
        )
