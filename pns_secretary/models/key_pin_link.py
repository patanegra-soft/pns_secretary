# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2025-2026 Patanegra Soft <https://patanegra.com>
"""The walkie's link for a temporary key PIN: the PIN rides after ``#``."""

from odoo import fields, models


class McpUserKeyPinLink(models.Model):
    _inherit = 'ai.mcp.user'

    secretary_pin_link = fields.Char(
        string='Secretary',
        compute='_compute_secretary_pin_link',
        groups='pns_ai_mcp.group_ai_admin',
        help='Opens the walkie with the PIN already typed. The part after # '
             'never reaches the server logs.',
    )

    def _compute_secretary_pin_link(self):
        base = (
            self.env['ir.config_parameter'].sudo().get_param('web.base.url') or ''
        ).rstrip('/')
        for record in self:
            pin = record.sudo().key_pin
            record.secretary_pin_link = (
                '%s/secretary/#pin=%s' % (base, pin) if base and pin else False
            )
