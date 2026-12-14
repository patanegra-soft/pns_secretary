# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2025-2026 Patanegra Soft <https://patanegra.com>
"""Secretary host identity and factory pin for ``self_secretary``."""
from odoo import api, models

from ..utils.secretary_identity import (
    MODULE_NAME,
    SECRETARY_AGENT_CODE,
    secretary_host_identity_registry,
)


class AIAgent(models.Model):
    _inherit = 'ai.agent'

    def _module_factory_seed(self):
        if self.code == SECRETARY_AGENT_CODE:
            return {
                'default_context_codes': (
                    '@pns_ai_mcp\n@pns_secretary\n@pns_business_area'
                ),
                'required_context_codes': 'self_secretary',
                'is_agent_conversational': True,
            }
        return super()._module_factory_seed()

    @api.model
    def _host_identity_registry(self):
        reg = dict(super()._host_identity_registry())
        reg.update(secretary_host_identity_registry(self.env))
        return reg

    @api.model
    def _secretary_pin_self_pack(self):
        """Keep the walkie identity pack on the Secretary agent after ``-u``."""
        from odoo.addons.pns_ai_mcp.utils.agent_identity import ensure_pin_token

        agent = self.search([('code', '=', SECRETARY_AGENT_CODE)], limit=1)
        if not agent:
            return True
        vals = {}
        new_req = ensure_pin_token(agent.required_context_codes, 'self_secretary')
        if new_req != (agent.required_context_codes or ''):
            vals['required_context_codes'] = new_req
        new_def = ensure_pin_token(agent.default_context_codes, '@pns_secretary')
        new_def = ensure_pin_token(new_def, '@pns_business_area')
        if new_def != (agent.default_context_codes or ''):
            vals['default_context_codes'] = new_def
        if vals:
            agent.write(vals)
        self._secretary_restore_brand_name(agent)
        return True

    def _secretary_restore_brand_name(self, agent):
        """Agents list brand. XML is noupdate=1; leftover msgstr stays otherwise."""
        langs = ['en_US']
        langs.extend(
            self.env['res.lang'].sudo().search([('active', '=', True)]).mapped(
                'code',
            )
        )
        seen = set()
        for code in langs:
            if not code or code in seen:
                continue
            seen.add(code)
            rec = agent.with_context(lang=code)
            if rec.name != MODULE_NAME:
                rec.write({'name': MODULE_NAME})
