# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""One row per phone, the shell it is actually running.

A field on the user would keep only the last phone that opened the
walkie. Two phones of the same person are two rows. The row is updated,
not appended: who to nudge is the phone that is still behind, not a log
of every morning it was opened.
"""
import os

from odoo import api, fields, models

from odoo.addons.pns_base.utils.compat import ODOO_VERSION

from ..utils.apk_version import version_code_from_apk, version_name_from_apk
from ..utils.branding import installed_module_version

APK_KEY = 'secretary'


class SecretaryPhone(models.Model):
    _name = 'secretary.phone'
    _description = 'Secretary phone'
    _order = 'seen desc, id desc'
    _rec_name = 'device_model'

    def init(self):
        super().init()
        self._drop_user_form_page()
        self._drop_knowledge_menu()

    @api.model
    def _drop_knowledge_menu(self):
        """Phones are not Knowledge. Knowledge feeds inference; a phone does not.

        The menu was shipped under AI Engine → Knowledge. Taking it out of
        the file does not remove it. This does, on the ``-u``.
        """
        menu = self.env.ref(
            'pns_secretary.menu_secretary_phones',
            raise_if_not_found=False,
        )
        if menu:
            menu.unlink()

    @api.model
    def _drop_user_form_page(self):
        """Phones are a Secretary list, not a tab on Settings → Users.

        The page was shipped once. Taking the record out of the file does
        not remove it. This does, on the ``-u``.
        """
        view = self.env.ref(
            'pns_secretary.view_users_form_secretary_phones',
            raise_if_not_found=False,
        )
        if view:
            view.unlink()

    user_id = fields.Many2one(
        'res.users', string='User', required=True,
        ondelete='cascade', index=True,
    )
    device_key = fields.Char(
        string='Device', required=True, index=True,
        help='The id the shell reported. From the Android app it is stable '
             'for this install. From a browser it is a number that phone '
             'invented and kept.',
    )
    hardware = fields.Boolean(
        string='From the app',
        help='The id came from the Android shell. Off, the browser invented '
             'it and it is not the hardware.',
    )
    device_model = fields.Char(
        string='Phone',
        help='What the shell called itself, such as the maker and the model. '
             'A browser leaves this empty.',
    )
    shell = fields.Char(
        string='PWA token',
        help='What the phone reported for the page. Shown as the same '
             'version line the phone itself prints.',
    )
    apk = fields.Integer(
        string='APK code',
        help='The versionCode of the Android shell. Used to tell which '
             'phone is behind. Not what a person reads.',
    )
    apk_name = fields.Char(
        string='APK name',
        help='The version name on the phone, such as 0.1.24. Empty when '
             'it opened in a browser.',
    )
    apk_key = fields.Char(
        string='App',
        help='Which Android app the phone runs. Each one updates from its '
             'own file. Empty when it opened in a browser.',
    )
    pwa = fields.Char(
        string='PWA version', compute='_compute_labels',
        help='The version line the phone shows.',
    )
    apk_label = fields.Char(
        string='APK version', compute='_compute_labels',
        help='The version name the phone shows, such as 0.1.24.',
    )
    seen = fields.Datetime(string='Seen', readonly=True)
    behind = fields.Boolean(
        string='Behind', compute='_compute_behind', search='_search_behind',
        help='The APK or the PWA on this phone is not what the server '
             'publishes now.',
    )

    if ODOO_VERSION >= 19:
        _user_device_uniq = models.Constraint(
            'unique(user_id, device_key)',
            'That phone is already listed for this user.',
        )
    else:
        _sql_constraints = [
            (
                'user_device_uniq',
                'unique(user_id, device_key)',
                'That phone is already listed for this user.',
            ),
        ]

    @api.depends('shell', 'apk', 'apk_name', 'apk_key')
    def _compute_labels(self):
        packages = {}
        for row in self:
            code, name = self._package_of(row.apk_key, packages)
            row.pwa = self._pwa_label(row.shell)
            row.apk_label = self._apk_label(row.apk, row.apk_name, code, name)

    @api.depends('shell', 'apk', 'apk_name', 'apk_key')
    def _compute_behind(self):
        module = self._module_version()
        packages = {}
        for row in self:
            code, name = self._package_of(row.apk_key, packages)
            shown_pwa = self._pwa_label(row.shell)
            shown_apk = self._apk_label(row.apk, row.apk_name, code, name)
            page_behind = bool(shown_pwa and module and shown_pwa != module)
            package_behind = bool(shown_apk and name and shown_apk != name)
            row.behind = page_behind or package_behind

    @api.model
    def _pwa_label(self, shell):
        """The version line, without the cache number hung on the end."""
        text = shell or ''
        cut = text.rpartition('.')
        if cut[2].isdigit() and cut[0].count('.') >= 4:
            return cut[0]
        return text

    @api.model
    def _apk_label(self, code, stored, published_code, published_name):
        """The version name. Never the internal versionCode."""
        if stored:
            return stored
        if code and published_code and code == published_code and published_name:
            return published_name
        return ''

    @api.model
    def _secretary_apks(self):
        """Every Android app this Odoo hands out, by the key the app carries.

        An addon with its own build of the shell extends this and adds its
        key, path and download name. The key is the APK_KEY of that build.
        """
        here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        return {
            APK_KEY: {
                'path': os.path.join(here, 'static', 'android', 'pns_secretary.apk'),
                'filename': 'pns_secretary.apk',
            },
        }

    @api.model
    def _secretary_apk(self, key):
        """The app for this key. No key is the generic one; an unknown key is none."""
        return self._secretary_apks().get((key or '').strip() or APK_KEY)

    def _module_version(self):
        try:
            return installed_module_version(self.env) or ''
        except Exception:
            return ''

    def _package_of(self, key, seen):
        """versionCode and versionName of the APK this key downloads."""
        key = (key or '').strip() or APK_KEY
        if key not in seen:
            code = 0
            name = ''
            apk = self._secretary_apk(key)
            if apk:
                try:
                    code = version_code_from_apk(apk['path']) or 0
                    name = version_name_from_apk(apk['path']) or ''
                except Exception:
                    code = 0
                    name = ''
            seen[key] = (code, name)
        return seen[key]

    def _search_behind(self, operator, value):
        want = bool(value) if operator == '=' else not bool(value)
        found = self.sudo().search([]).filtered(lambda row: bool(row.behind) == want)
        return [('id', 'in', found.ids)]

    @api.model
    def note(self, user, device, model, shell, apk=0, apk_name='', hardware=False,
             apk_key=''):
        """Write what this phone is running. The same phone updates its row."""
        device = (device or '').strip()
        if not user or not device:
            return self.browse()
        shell = (shell or '').strip()
        model = (model or '').strip()
        try:
            apk = int(apk or 0)
        except (TypeError, ValueError):
            apk = 0
        apk_name = (apk_name or '').strip()
        row = self.sudo().search([
            ('user_id', '=', user.id),
            ('device_key', '=', device),
        ], limit=1)
        vals = {
            'user_id': user.id,
            'device_key': device,
            'device_model': model or (row.device_model if row else False),
            'hardware': bool(hardware),
            'shell': shell,
            'seen': fields.Datetime.now(),
        }
        if apk:
            vals['apk'] = apk
        if apk_name:
            vals['apk_name'] = apk_name
        apk_key = (apk_key or '').strip()
        if apk_key:
            vals['apk_key'] = apk_key
        if row:
            row.write(vals)
            return row
        return self.sudo().create(vals)
