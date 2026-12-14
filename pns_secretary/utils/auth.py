# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2025-2026 Patanegra Soft <https://patanegra.com>
"""Resolve the MCP user from the same carnet /mcp accepts."""

import logging

from odoo import _, SUPERUSER_ID
from odoo.exceptions import AccessError
from odoo.http import request

_logger = logging.getLogger(__name__)


def require_same_user(env, user):
    """A public method can be handed any user. Only that person, or the system, passes.

    ``sudo()`` skips the record rule, so this has to run before it.
    """
    if getattr(env, 'su', False) or env.user._is_superuser():
        return
    uid = 0
    try:
        if user is not None and getattr(user, 'ids', None) is not None:
            uid = int(user.id or 0)
        else:
            uid = int(user or 0)
    except (TypeError, ValueError):
        uid = 0
    if not uid or uid != env.uid:
        raise AccessError(_('Only the owner can open this Secretary row.'))


def extract_api_key(req=None, payload=None):
    """The key from a header or the JSON body. Never from the address.

    An address ends up in access logs, proxies and the browser history.
    """
    req = req or request
    httpreq = getattr(req, 'httprequest', None)
    headers = httpreq.headers if httpreq is not None else {}
    raw = (
        headers.get('X-Mcp-Token')
        or headers.get('X-MCP-API-Key')
        or headers.get('X-Mcp-Api-Key')
    )
    if not raw:
        auth = headers.get('Authorization') or ''
        if auth.lower().startswith('bearer '):
            raw = auth[7:].strip()
    if not raw and isinstance(payload, dict):
        raw = payload.get('api_key')
    if isinstance(raw, str):
        raw = raw.strip()
    return raw or None


def env_for_api_key(req=None, payload=None):
    """Return an Environment bound to the MCP user, or None."""
    req = req or request
    raw = extract_api_key(req, payload=payload)
    if not raw:
        return None
    try:
        from odoo.addons.pns_ai_mcp.utils.api_key import hash_api_key
    except ImportError:
        _logger.exception('Secretary: cannot import hash_api_key')
        return None
    env_su = req.env(user=SUPERUSER_ID)
    if 'ai.mcp.user' not in env_su:
        return None
    rec = env_su['ai.mcp.user'].search(
        [('mcp_api_key_hash', '=', hash_api_key(raw))],
        limit=1,
    )
    if not rec or not rec.user_id or not rec.user_id.active:
        return None
    user = rec.user_id
    ctx = dict(req.env.context)
    lang = (user.lang or '').strip()
    if lang:
        ctx['lang'] = lang
    return req.env(user=user.id, context=ctx)
