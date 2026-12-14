# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2025-2026 Patanegra Soft <https://patanegra.com>
# Odoo reads this file with ast.literal_eval — no module docstring before `{`.
# Odoo 15: the owl1 module with this manifest (i.sh, t.sh and install_flat.sh
# install it as __manifest__.py). Assets go here; 15 has no web.assets_backend
# template to inherit. The rest matches __manifest__.py.

{
    'name': 'Secretary',
    'version': '15.0.1.0.806',
    'images': ['static/description/banner_store.png'],
    'category': 'Patanegra AI/Agents',
    'summary': 'Voice PWA host for the PNS AI Engine (walkie-talkie).',
    'description': """
Part of Patanegra Soft Suite (pns_suite). Consumes the Patanegra Application Agent Protocol (PAAP).

Secretary is a voice-first Progressive Web App for Odoo users who already have
an MCP API key. It talks to the inference engine (AgentEngine) in-process.
It is not an MCP JSON-RPC client and does not depend on Chatboo.

Open /secretary on this Odoo. Brand (name + icon) is configurable; defaults
are PNS Secretary and the module icon. Chat identity is a separate field.
""",
    'author': 'PATANEGRA Soft',
    'website': 'https://github.com/patanegra-soft/pns_secretary',
    # Apache License 2.0 — see LICENSE file
    'license': 'Other OSI approved licence',
    'depends': ['web', 'mail', 'pns_base', 'pns_ai_mcp'],
    'assets': {
        'web.assets_backend': [
            'pns_secretary/static/src/css/copy_char.css',
            'pns_secretary/static/src/css/file_drop.css',
            'pns_secretary/static/src/js/copy_char_widget_v14.js',
            'pns_secretary/static/src/js/secretary_script_tree_v14.js',
            'pns_secretary/static/src/js/pdf_progress_v14.js',
            'pns_secretary/static/src/js/file_drop_v14.js',
        ],
    },
    'data': [
        'security/secretary_security.xml',
        'security/ir.model.access.csv',
        'data/ai_agent_data.xml',
        'data/ai_agent_conversational.xml',
        'data/ir_config_parameter.xml',
        'data/secretary_context_data.xml',
        'data/secretary_draft_cron.xml',
        'data/secretary_session_cron.xml',
        'views/secretary_script_template_views.xml',
        'views/secretary_script_picker_views.xml',
        'views/secretary_script_tools_views.xml',
        'views/secretary_phone_views.xml',
        'views/res_config_settings_mcp_agents_views.xml',
        'views/ai_log_door_views.xml',
        'views/ai_mcp_user_views.xml',
    ],
    'uninstall_hook': 'uninstall_hook',
    'installable': True,
    'application': True,
    'auto_install': False,
}
