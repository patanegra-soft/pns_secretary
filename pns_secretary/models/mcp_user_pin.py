# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2025-2026 Patanegra Soft <https://patanegra.com>
"""Drop leftover Secretary PIN columns (Odoo 14 skips leftover 3.1.*)."""

from odoo import models

_PIN_COLUMNS = (
    'secretary_pin',
    'secretary_pin_hash',
    'secretary_pin_state',
)

# Not view_mcp_user_*_secretary_pin: those names carry the Secretary link column now.
_PIN_VIEW_XMLIDS = (
    'pns_secretary.view_secretary_pin_wizard_form',
)


class AiMcpUser(models.Model):
    _inherit = 'ai.mcp.user'

    def init(self):
        super().init()
        cr = self.env.cr
        for col in _PIN_COLUMNS:
            cr.execute(
                "SELECT 1 FROM information_schema.columns "
                "WHERE table_name = 'ai_mcp_user' AND column_name = %s",
                (col,),
            )
            if cr.fetchone():
                cr.execute('ALTER TABLE ai_mcp_user DROP COLUMN "%s"' % col)
        cr.execute(
            "SELECT 1 FROM information_schema.tables "
            "WHERE table_name = 'secretary_pin_wizard'"
        )
        if cr.fetchone():
            cr.execute('DROP TABLE IF EXISTS secretary_pin_wizard CASCADE')
        for xid in _PIN_VIEW_XMLIDS:
            rec = self.env.ref(xid, raise_if_not_found=False)
            if rec:
                rec.unlink()
        access = self.env['ir.model.access'].sudo().search([
            ('name', '=', 'secretary.pin.wizard.admin'),
        ])
        if access:
            access.unlink()
