# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""Walkie choices that belong to the person, not to the phone or the instance.

Flavour is who spends. Layout and sounds are taste. Another device —or a
reinstall— finds what they left. Written as the system: the door user owns
the choice but not the right to edit their own record.
"""
import json

from odoo import _, fields, models
from odoo.exceptions import AccessError

from ..utils.fab_layout import LAYOUTS, normalize_layout, read_layout
from ..utils.sounds import normalize_sounds

AI = 'ai'
PLAIN = 'plain'
AI_CONVERSATIONAL_GROUP = 'pns_ai_mcp.group_ai_conversational'
ICON_PX_MIN = 18
ICON_PX_MAX = 40
ICON_PX_DEFAULT = 29


def icon_px_of(value):
    """18–40. Missing or zero is 29, the middle of the range."""
    try:
        number = int(value)
    except (TypeError, ValueError):
        return ICON_PX_DEFAULT
    if not number:
        return ICON_PX_DEFAULT
    if number < ICON_PX_MIN:
        return ICON_PX_MIN
    if number > ICON_PX_MAX:
        return ICON_PX_MAX
    return number


class ResUsers(models.Model):
    _inherit = 'res.users'

    secretary_flavour = fields.Selection(
        [(AI, 'With AI'), (PLAIN, 'Without AI')],
        string='Walkie mode',
        default=AI,
        help='Which side of the walkie this user opens. The AI side is only '
             'for users with conversational AI permission; anyone else is on '
             'the plain side whatever this says.',
    )
    secretary_fab_layout = fields.Selection(
        list(LAYOUTS),
        string='Floating button menu',
        help='How the button over the dock opens. Fan: the kinds swing out '
             'around it, and the one you tap swings its own three out. '
             'List: every option at once, in a single column. Empty is the '
             'list.',
    )
    secretary_sounds = fields.Text(
        string='Walkie sounds',
        help='Which walkie cues this user keeps on. Empty means all on.',
    )
    secretary_icon_px = fields.Integer(
        string='Action icons',
        default=ICON_PX_DEFAULT,
        help='Pixel size of this user\'s walkie action icons. From 18 to 40. '
             'Empty is 29.',
    )
    secretary_card_compact = fields.Boolean(
        string='Compact card',
        default=True,
        help='When set, a field name and its value share a line when they '
             'fit. Otherwise the name is always on its own line. On for a '
             'new user.',
    )

    def _secretary_may_use_ai(self):
        """Whether this user is allowed on the side that spends tokens."""
        self.ensure_one()
        try:
            return self.sudo().has_group(AI_CONVERSATIONAL_GROUP)
        except Exception:
            return False

    def secretary_flavour_now(self):
        """The mode this user is really in, permission included."""
        self.ensure_one()
        if not self._secretary_may_use_ai():
            return PLAIN
        return self.sudo().secretary_flavour or AI

    def _secretary_require_self(self):
        """RPC can name any user. Only that user, or the system, may write here.

        The writes below run in ``sudo()``, which skips the access rights on
        ``res.users``, so the check has to happen before them.
        """
        if self.env.su or self.env.user._is_superuser():
            return
        if self.id != self.env.uid:
            raise AccessError(_('Only that user can change their walkie.'))

    def set_secretary_flavour(self, flavour):
        """Store the choice and answer with the one that ended up in force.

        A caller with no say gets no error and no change: the door is closed
        here, where it cannot be talked out of by a phone.
        """
        self.ensure_one()
        self._secretary_require_self()
        if flavour == AI and not self._secretary_may_use_ai():
            return PLAIN
        wanted = AI if flavour == AI else PLAIN
        self.sudo().write({'secretary_flavour': wanted})
        return self.secretary_flavour_now()

    def secretary_prefs_now(self):
        """Layout and sounds as the phone should paint them."""
        self.ensure_one()
        raw = self.sudo().secretary_sounds or ''
        try:
            stored = json.loads(raw) if raw else {}
        except (TypeError, ValueError):
            stored = {}
        if not isinstance(stored, dict):
            stored = {}
        return {
            'fab_layout': read_layout(self),
            'sounds': normalize_sounds(stored),
            'card_compact': bool(self.sudo().secretary_card_compact),
            'icon_px': icon_px_of(self.sudo().secretary_icon_px),
        }

    def set_secretary_prefs(self, layout=None, sounds=None, card_compact=None,
                            icon_px=None):
        """Store what the drawer accepted. Missing parts stay as they are."""
        self.ensure_one()
        self._secretary_require_self()
        vals = {}
        if layout is not None:
            vals['secretary_fab_layout'] = normalize_layout(layout)
        if sounds is not None:
            vals['secretary_sounds'] = json.dumps(normalize_sounds(sounds))
        if card_compact is not None:
            vals['secretary_card_compact'] = bool(card_compact)
        if icon_px is not None:
            vals['secretary_icon_px'] = icon_px_of(icon_px)
        if vals:
            self.sudo().write(vals)
        return self.secretary_prefs_now()

    def init(self):
        """The compact card shipped off. One pass turns that first value on.

        A later choice to turn it off stays off: the mark is written once.
        """
        super().init()
        icp = self.env['ir.config_parameter'].sudo()
        key = 'pns_secretary.card_compact_default_on'
        if not icp.get_param(key):
            self.env.cr.execute(
                "UPDATE res_users SET secretary_card_compact = TRUE "
                "WHERE secretary_card_compact IS NOT TRUE"
            )
            icp.set_param(key, '1')
        # The first icon size was 27, off the middle of 18–40. One pass
        # moves that factory number to 29. A later choice of 27 stays.
        middle = 'pns_secretary.icon_px_middle'
        if icp.get_param(middle):
            return
        self.env.cr.execute(
            "UPDATE res_users SET secretary_icon_px = 29 "
            "WHERE secretary_icon_px IS NULL "
            "OR secretary_icon_px IN (0, 27)"
        )
        icp.set_param(middle, '1')
        # Folding shipped past 30 rows. One pass starts it at the first row.
        # A later choice of 30 stays.
        fold_key = 'pns_secretary.fold_from_one'
        if not icp.get_param(fold_key):
            raw = icp.get_param('pns_secretary.fold_at')
            if raw in (None, False, '', '30'):
                icp.set_param('pns_secretary.fold_at', '1')
            icp.set_param(fold_key, '1')
