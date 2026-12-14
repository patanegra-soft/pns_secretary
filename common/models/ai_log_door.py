# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""Secretary's door on the engine's activity log and change journal.

The engine lists only its own doors (MCP client, internal). Secretary adds
the one it stamps on the request and the engine env (``mcp_source_channel``).
"""
from odoo import fields, models

from ..utils.secretary_identity import MODULE_NAME, SECRETARY_DOOR

DOOR = (SECRETARY_DOOR, MODULE_NAME)


def _keep_rows(records):
    """Old rows keep the door they came by when Secretary is uninstalled."""


class AiLog(models.Model):
    _inherit = 'ai.log'

    origin = fields.Selection(
        selection_add=[DOOR],
        ondelete={DOOR[0]: _keep_rows},
    )


class AiChangeJournal(models.Model):
    _inherit = 'ai.change.journal'

    origin = fields.Selection(
        selection_add=[DOOR],
        ondelete={DOOR[0]: _keep_rows},
    )
