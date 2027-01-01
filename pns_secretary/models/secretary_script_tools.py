# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""Scripts Tools: same three jobs as skills.

- **Restore** throws the scripts away and takes what the owner of the
  record publishes. That is the only thing the seed itself will never
  do on its own.
- **Export** writes today's scripts to a file. Nothing in the database
  moves.
- **Import** puts a file back, which overwrites what is here now.

Restore is the dangerous one, because what it replaces is work
somebody did by hand and there is no file of it anywhere. Hence the
order of the buttons, and hence Export sitting right next to it.
"""
from odoo import _, fields, models
from odoo.exceptions import UserError

from odoo.addons.pns_ai_mcp.utils import mcp_ui
from odoo.addons.pns_ai_mcp.utils.import_export_guard import ensure_ai_admin
from odoo.addons.pns_base.utils.compat import binary_bytes


class SecretaryScriptToolsWizard(models.TransientModel):
    _name = 'secretary.script.tools.wizard'
    _inherit = ['pns.operation.report.wizard']
    _description = 'Scripts Tools'

    replace_existing = fields.Boolean(
        string='Overwrite matching scripts',
        default=True,
        help='When restoring from the module or importing a file: overwrite '
             'a script whose key is already here. Unticked, only the missing '
             'ones are added and what is here is left alone. Neither job '
             'deletes a script.',
    )

    def action_reload(self):
        """Take the module's scripts again, over whatever is here."""
        self.ensure_one()
        ensure_ai_admin(self.env)
        stats = self.env['secretary.script.template'].sudo().reload_from_seed(
            replace_existing=self.replace_existing,
        )
        return self._apply_operation_result(
            view_xmlid='pns_secretary.view_secretary_script_tools_result_form',
            created=stats.get('created', 0),
            updated=stats.get('updated', 0),
            skipped=stats.get('skipped', 0),
            title=_('Secretary scripts'),
        )

    def action_export(self):
        """Write every script to a file. Nothing here changes."""
        self.ensure_one()
        ensure_ai_admin(self.env)
        Template = self.env['secretary.script.template'].sudo()
        data = Template.backup_payload()
        count = len(data['scripts'])
        filename = mcp_ui.build_export_filename(
            self.env, 'secretary_scripts', 'json',
        )
        attachment = mcp_ui.write_json_attachment(self.env, filename, data)
        return mcp_ui.open_json_export_wizard(
            self.env,
            dialog_title=_('Secretary scripts export'),
            summary_text=_('%s scripts written to the file.') % count,
            count=count,
            attachment=attachment,
        )

    def action_import(self):
        ensure_ai_admin(self.env)
        return self.env['secretary.script.restore.wizard'].action_open()


class SecretaryScriptRestoreWizard(models.TransientModel):
    _name = 'secretary.script.restore.wizard'
    _inherit = ['pns.operation.report.wizard']
    _description = 'Import Secretary scripts from a file'

    json_file = fields.Binary(
        string='File (.json or .zip)', required=True, attachment=True,
    )
    filename = fields.Char(string='File name')
    replace_existing = fields.Boolean(
        string='Overwrite matching scripts', default=True,
    )

    def action_open(self):
        ensure_ai_admin(self.env)
        return {
            'type': 'ir.actions.act_window',
            'name': _('Import Secretary scripts'),
            'res_model': self._name,
            'view_mode': 'form',
            'views': [[False, 'form']],
            'target': 'new',
        }

    def action_import(self):
        self.ensure_one()
        ensure_ai_admin(self.env)
        if not self.json_file:
            raise UserError(_('Upload a file first.'))
        try:
            raw = binary_bytes(self.json_file)
            data, warnings = mcp_ui.extract_json_from_upload(
                raw, expect_list=False,
            )
        except Exception as err:
            raise UserError(_('Error reading the file: %s') % err)
        stats = self.env['secretary.script.template'].sudo().restore_backup(
            data, replace_existing=self.replace_existing,
        )
        return self._apply_operation_result(
            view_xmlid='pns_secretary.view_secretary_script_restore_result_form',
            created=stats['created'],
            updated=stats['updated'],
            skipped=stats['skipped'],
            errors=stats['errors'],
            warnings=list(warnings or []) + stats['warnings'],
            title=_('Secretary scripts'),
        )
