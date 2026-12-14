# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""Fields taken off a view and onto a script.

Typing column names into a script is how a script ends up asking for a
column that was renamed two versions ago. A view of the model already has
the list, already in an order somebody thought about, so the fields are
picked off it.

Taken once and copied. The view is a place to pick from, not something the
script hangs off: edited next month, the view changes and the script does
not, which is the whole point of the script being written down.
"""
from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

from ..utils.view_fields import fields_in_arch


class SecretaryScriptPicker(models.TransientModel):
    _name = 'secretary.script.picker'
    _description = 'Take fields from a view onto a script'

    template_id = fields.Many2one(
        'secretary.script.template', string='Script', required=True,
        ondelete='cascade', readonly=True,
    )
    model_name = fields.Char(
        string='Model', related='template_id.model_name', readonly=True,
    )
    view_id = fields.Many2one(
        'ir.ui.view', string='View',
        help='A view of this model. Its fields are offered below, in the '
             'order the view lists them.',
    )
    line_ids = fields.One2many(
        'secretary.script.picker.line', 'picker_id', string='Fields',
    )

    @api.onchange('view_id')
    def _onchange_view_id(self):
        """Read the view once, and offer what it lists that is not already on."""
        self.line_ids = [(5, 0, 0)]
        if not self.view_id or not self.model_name:
            return
        self.line_ids = [
            (0, 0, offer) for offer in self._offers_of(self.view_id)
        ]

    def _offers_of(self, view):
        """What this view lists that this script could still ask for."""
        from odoo.addons.pns_ai_mcp.utils import required_fields

        model = self.model_name
        if not model or model not in self.env:
            return []
        Model = self.env[model]
        already = {line.field_name for line in self.template_id.line_ids}
        born_with = set(self.template_id.kind_id.fixed_values())
        out = []
        for name in fields_in_arch(view.arch_db):
            if name in already or name in born_with:
                continue
            field = Model._fields.get(name)
            if field is None or not getattr(field, 'store', False):
                continue
            # Nothing can be dictated into a field the ORM will not let
            # anybody write.
            if getattr(field, 'readonly', False):
                continue
            out.append({
                'field_name': name,
                'label': required_fields._label_of(Model, name),
                'field_type': field.type,
                'required': bool(getattr(field, 'required', False)),
            })
        return out

    def action_take(self):
        """Put the ticked ones at the end of the script."""
        self.ensure_one()
        picked = self.line_ids.filtered(lambda line: line.take)
        if not picked:
            raise ValidationError(_('Tick at least one field to add.'))
        template = self.template_id
        # Taken onto a table they are columns; onto a filter they are
        # asked. The job of the script is that difference, not a flag
        # on the line.
        order = max(template.line_ids.mapped('sequence') or [0])
        added = []
        for line in picked:
            order += 10
            added.append((0, 0, {
                'sequence': order,
                'field_name': line.field_name,
                'label': line.label or '',
                'required': line.required,
            }))
        template.write({'line_ids': added})
        return {'type': 'ir.actions.act_window_close'}


class SecretaryScriptPickerLine(models.TransientModel):
    _name = 'secretary.script.picker.line'
    _description = 'A field on offer from a view'
    _order = 'id'

    picker_id = fields.Many2one(
        'secretary.script.picker', required=True, ondelete='cascade',
    )
    take = fields.Boolean(string='Take it')
    field_name = fields.Char(string='Field', readonly=True)
    field_type = fields.Char(string='Type', readonly=True)
    label = fields.Char(
        string='Called',
        help='What it will be called on the script. The model\'s own name '
             'to start with, and one word beats four.',
    )
    required = fields.Boolean(
        help='The card is not done until this has been said. Ticked on its '
             'own when the model refuses to write the record without it.',
    )
