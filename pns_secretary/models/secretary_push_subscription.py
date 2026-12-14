# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2025-2026 Patanegra Soft <https://patanegra.com>
"""Web Push endpoints for one MCP user (one phone install)."""

import logging

from odoo import api, fields, models

from odoo.addons.pns_base.utils.compat import ODOO_VERSION

from ..utils.web_push import endpoint_refused

_logger = logging.getLogger(__name__)


class SecretaryPushSubscription(models.Model):
    _name = 'secretary.push.subscription'
    _description = 'Secretary Push Subscription'
    _order = 'id desc'

    user_id = fields.Many2one(
        'res.users', string='User', required=True,
        ondelete='cascade', index=True,
    )
    endpoint = fields.Char(string='Endpoint', required=True, index=True)
    p256dh = fields.Char(string='p256dh', required=True)
    auth = fields.Char(string='auth', required=True)

    if ODOO_VERSION >= 19:
        _endpoint_uniq = models.Constraint(
            'unique(endpoint)',
            'This push endpoint is already stored.',
        )
    else:
        _sql_constraints = [
            (
                'endpoint_uniq',
                'unique(endpoint)',
                'This push endpoint is already stored.',
            ),
        ]

    @api.model
    def remember(self, user, endpoint, p256dh, auth):
        endpoint = (endpoint or '').strip()
        p256dh = (p256dh or '').strip()
        auth = (auth or '').strip()
        if not endpoint or not p256dh or not auth:
            return self.browse()
        refused = endpoint_refused(endpoint)
        if refused:
            _logger.warning('Secretary: push subscription refused: %s', refused)
            return self.browse()
        existing = self.sudo().search([('endpoint', '=', endpoint)], limit=1)
        vals = {
            'user_id': user.id,
            'endpoint': endpoint,
            'p256dh': p256dh,
            'auth': auth,
        }
        if existing:
            existing.write(vals)
            return existing
        return self.sudo().create(vals)
