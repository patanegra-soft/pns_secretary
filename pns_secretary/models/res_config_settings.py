# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2025-2026 Patanegra Soft <https://patanegra.com>
"""Secretary Settings: PWA brand and chat identity (not the same field)."""

import base64
import os

from odoo import _, fields, models
from odoo.exceptions import UserError

from odoo.addons.pns_base.utils.compat import binary_bytes

from ..utils.branding import (
    DEFAULT_PWA_NAME,
    ICP_PWA_ASSET_VERSION,
    ICP_PWA_ICON,
    ICP_PWA_NAME,
    bump_asset_version,
    looks_like_svg,
    read_branding,
)
from ..utils.base_host import PLAY_URL, origin_from_base_url
from ..utils.warn_delay import (
    DEFAULT_WARN_DELAY, ICP_OWED_PAUSE, ICP_WARN_DELAY, warn_delay_seconds,
)
from ..utils.talk_beat import (
    DEFAULT_TALK_BEAT, ICP_TALK_BEAT, talk_beat_from_setting, talk_beat_seconds,
)
from ..utils.row_limits import read_limits, write_limits
from ..utils.secretary_identity import ICP_IDENTITY, read_identity_name
from ..utils.open_text import ICP_UPPERCASE, shout_on


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    secretary_pwa_name = fields.Text(
        string='PWA name',
        help='Name shown in the app drawer. Press Enter for a second line. '
             'The home-screen label is one line (the phone wraps it if it '
             'wants). Default: PNS Secretary. After saving, phones may '
             'need a reinstall before the home-screen label and icon '
             'change (especially iOS).',
        default=DEFAULT_PWA_NAME,
    )
    secretary_pwa_icon = fields.Binary(
        string='PWA icon',
        help='PNG or JPEG for the installer (192 and 512). SVG is not a PWA '
             'icon: the phone needs a raster file. Empty = module icon. '
             'Saving bumps the PWA asset version so the Service Worker '
             'drops the old cache. Reinstall if the home-screen icon stays old.',
    )
    secretary_pwa_asset_version = fields.Integer(
        string='PWA asset version',
        readonly=True,
        help='Increments when name or icon is saved. Used on manifest and icon URLs.',
    )
    secretary_app_shipped = fields.Boolean(
        string='Android app on this server',
        readonly=True,
    )
    secretary_app_url = fields.Char(
        string='Secretary on Google Play',
        readonly=True,
        help='The generic app, the same for every Odoo. It asks for the '
             'address on its first screen. IT uses it on test databases.',
    )
    secretary_app_base = fields.Char(
        string='Odoo address',
        readonly=True,
        help='Paste this into the app on the phone, on its first screen. '
             'The whole address, https:// included.',
    )
    secretary_pwa_url = fields.Char(
        string='Link to install the PWA',
        readonly=True,
        help='Send it to the phone and open it in its browser, which '
             'installs it. Do not open it in Odoo.',
    )
    secretary_pwa_web_url = fields.Char(
        string='Use it without installing',
        readonly=True,
        help='The PWA in a tab of the browser, on the phone or the computer.',
    )
    secretary_identity = fields.Char(
        string='Chat identity',
        help='Name the model answers with when asked who it is. Not the PWA '
             'name on the phone. Empty = module name (Secretary).',
    )
    secretary_choices_max = fields.Integer(string='Name search', default=20)
    secretary_choices_unlimited = fields.Boolean(string='No limit')
    secretary_options_max = fields.Integer(string='Closed list', default=40)
    secretary_options_unlimited = fields.Boolean(string='No limit')
    secretary_list_max = fields.Integer(string='Table rows', default=100)
    secretary_list_unlimited = fields.Boolean(string='No limit')
    secretary_fold_at = fields.Integer(string='Fold from', default=1)
    secretary_fold_unlimited = fields.Boolean(string='No limit')
    secretary_uppercase_text = fields.Boolean(
        string='Uppercase open text',
        default=True,
        help='Voice notes, names, script answers and other free text are '
             'stored in capitals. A date is shown in the format of the '
             'active language. Off keeps the case that was said or typed.',
    )
    secretary_warn_delay_seconds = fields.Integer(
        string='Seconds before a spoken warning',
        default=DEFAULT_WARN_DELAY,
        help='The card shows the notice at once. The voice waits this long, '
             'and stays quiet if you keep dictating. Zero says it at once. '
             'The same wait covers what is still missing and a card ready '
             'to modify or validate.',
    )
    secretary_talk_beat_seconds = fields.Float(
        string='Talk beat (seconds)',
        digits=(16, 2),
        default=DEFAULT_TALK_BEAT,
        help='How long one pulse of the talk witness lasts. The stripe and '
             'the corner dot share it. Decimals are allowed. Empty uses 0.75.',
    )

    def _secretary_base_url(self):
        return (
            self.env['ir.config_parameter'].sudo().get_param('web.base.url') or ''
        ).rstrip('/')

    def _secretary_app_base(self):
        """What the app asks for on its first screen: scheme and host."""
        return origin_from_base_url(self._secretary_base_url())

    def _secretary_pwa_url(self):
        base = self._secretary_base_url()
        if base:
            return '%s/secretary/' % base
        return '/secretary/'

    def _secretary_app_shipped(self):
        """An APK this server would hand out is on disk. The PWA alone ships none."""
        apks = self.env['secretary.phone']._secretary_apks()
        return any(os.path.isfile(apk['path']) for apk in apks.values())

    def get_values(self):
        res = super(ResConfigSettings, self).get_values()
        brand = read_branding(self.env)
        res.update({
            'secretary_pwa_name': brand['name'],
            'secretary_pwa_icon': brand.get('icon_b64') or False,
            'secretary_pwa_asset_version': brand['version'],
            'secretary_app_shipped': self._secretary_app_shipped(),
            'secretary_app_url': PLAY_URL,
            'secretary_app_base': self._secretary_app_base(),
            'secretary_pwa_url': self._secretary_pwa_url(),
            'secretary_pwa_web_url': self._secretary_pwa_url(),
            'secretary_identity': read_identity_name(self.env),
        })
        caps = read_limits(self.env)
        res.update({
            'secretary_choices_max': caps['choices']['max'],
            'secretary_choices_unlimited': caps['choices']['unlimited'],
            'secretary_options_max': caps['options']['max'],
            'secretary_options_unlimited': caps['options']['unlimited'],
            'secretary_list_max': caps['list']['max'],
            'secretary_list_unlimited': caps['list']['unlimited'],
            'secretary_fold_at': caps['fold']['max'],
            'secretary_fold_unlimited': caps['fold']['unlimited'],
            'secretary_warn_delay_seconds': warn_delay_seconds(self.env),
            'secretary_talk_beat_seconds': talk_beat_seconds(self.env),
            'secretary_uppercase_text': shout_on(self.env),
        })
        return res

    def action_open_secretary_mcp_users(self):
        return self.env['ai.mcp.user'].action_open_mcp_users_list()

    def action_open_secretary_scripts(self):
        """What the walkie asks for, in the order it asks. Read here, not dictated."""
        return self.env['ir.actions.act_window']._for_xml_id(
            'pns_secretary.action_secretary_script_template',
        )

    def action_open_secretary_phones(self):
        """Which phone is on which version. Not a tab on the user."""
        return self.env['ir.actions.act_window']._for_xml_id(
            'pns_secretary.action_secretary_phone',
        )

    def action_open_secretary_settings(self):
        """The walkie's own page in Settings. AI Engine only points here."""
        return {
            'type': 'ir.actions.act_window',
            'name': _('Secretary'),
            'res_model': 'res.config.settings',
            'view_mode': 'form',
            'target': 'inline',
            'context': {'module': 'pns_secretary', 'bin_size': False},
        }

    def _secretary_icon_b64(self):
        icon = self.secretary_pwa_icon
        if not icon:
            return ''
        try:
            raw = binary_bytes(icon)
        except (TypeError, ValueError):
            raw = b''
        if not raw or looks_like_svg(raw):
            raise UserError(_(
                'The PWA icon must be a PNG or JPEG, not an SVG.'
            ))
        return base64.b64encode(raw).decode('ascii')

    def _warn_delay_seconds(self):
        """Zero says the warning at once. A blank is the factory wait."""
        try:
            number = int(self.secretary_warn_delay_seconds)
        except (TypeError, ValueError):
            return DEFAULT_WARN_DELAY
        if number < 0:
            return DEFAULT_WARN_DELAY
        return number

    def _talk_beat_seconds(self):
        """Empty, zero or a negative number is the factory beat."""
        return talk_beat_from_setting(self.secretary_talk_beat_seconds)

    def set_values(self):
        super(ResConfigSettings, self).set_values()
        ICP = self.env['ir.config_parameter'].sudo()
        prev = read_branding(self.env)
        name = (self.secretary_pwa_name or '').strip() or DEFAULT_PWA_NAME
        icon = self._secretary_icon_b64()
        ICP.set_param(ICP_PWA_NAME, name)
        ICP.set_param(ICP_PWA_ICON, icon or '')
        ICP.set_param(ICP_IDENTITY, (self.secretary_identity or '').strip())
        ICP.set_param(ICP_WARN_DELAY, str(self._warn_delay_seconds()))
        ICP.set_param(ICP_TALK_BEAT, str(self._talk_beat_seconds()))
        ICP.set_param(
            ICP_UPPERCASE,
            'True' if self.secretary_uppercase_text else 'False',
        )
        old = ICP.search([('key', '=', ICP_OWED_PAUSE)], limit=1)
        if old:
            old.unlink()
        write_limits(self.env, {
            'choices': {
                'max': self.secretary_choices_max,
                'unlimited': self.secretary_choices_unlimited,
            },
            'options': {
                'max': self.secretary_options_max,
                'unlimited': self.secretary_options_unlimited,
            },
            'list': {
                'max': self.secretary_list_max,
                'unlimited': self.secretary_list_unlimited,
            },
            'fold': {
                'max': self.secretary_fold_at,
                'unlimited': self.secretary_fold_unlimited,
            },
        })
        changed = (
            name != prev['name']
            or (icon or '') != (prev.get('icon_b64') or '')
        )
        if changed:
            bump_asset_version(self.env)
        # Keep a readable version on the form after save.
        ICP.set_param(
            ICP_PWA_ASSET_VERSION,
            str(read_branding(self.env)['version']),
        )
