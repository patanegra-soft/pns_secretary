# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""Kinds of photo capture. A model that inherits the mixin and names a code is one.

Tickets is the first. Another addon plugs in a kind the same way: install it
and the phone offers it; uninstall it and it goes. Secretary does not name it.
"""

import json

from odoo import _, api, models

from odoo.addons.pns_base.utils.compat import check_access


def capture_models(env):
    """``{code: model}`` of every capture kind in this database."""
    found = {}
    for name in list(env.registry.models):
        cls = env.registry[name]
        code = getattr(cls, '_secretary_capture_code', None)
        if code and not cls._abstract and not cls._transient:
            found[code] = env[name]
    return found


class SecretaryCaptureMixin(models.AbstractModel):
    _name = 'secretary.capture.mixin'
    _description = 'Secretary capture kind'

    _secretary_capture_code = None
    # The ai.context the photo reader is given for this kind.
    _secretary_capture_context = None
    # Lower comes first on the phone's menu.
    _secretary_capture_sequence = 100

    @api.model
    def _capture_offered(self, user):
        """Whether this user may start this kind on the phone. Default: create right."""
        try:
            check_access(self.with_user(user), 'create')
        except Exception:
            return False
        return True

    @api.model
    def _capture_card(self):
        """What the phone paints: code, label, columns (``key``, ``label``) and
        ``ready``, the sentence the pocket says when the pile is read.

        A column with key ``place`` puts the photo's map pin there. Without
        one, the pin goes just before the voice note. ``kind`` heads the
        column of the row's kind. ``share`` (``{name}`` of the zip) and ``link``
        offer those buttons; ``link`` brings its words (``drag``, ``pick``, ``ask``,
        ``amount``). ``locked`` is what a tap on a closed row says; without it, nothing.
        """
        return {
            'code': self._secretary_capture_code,
            'label': self._description,
            'columns': [],
            'ready': _('The captures are ready.'),
        }

    @api.model
    def _capture_message(self):
        """What the photo reader is asked. Empty when the context is missing or off."""
        code = self._secretary_capture_context
        if not code or 'ai.context' not in self.env:
            return ''
        from ..utils.capture_read import context_body

        ctx = self.env['ai.context'].sudo().search([
            ('code', '=', code), ('active', '=', True),
        ], limit=1)
        return context_body(ctx.content or '')

    @api.model
    def _capture_save(self, line, content):
        """Store one answer of the reader on its line. Default: the JSON as it came."""
        from ..utils.capture_read import reading_object

        line.write({
            'state': 'done',
            'fields_json': json.dumps(reading_object(content or ''), ensure_ascii=False),
            'error': False,
        })

    @api.model
    def _capture_unfinished(self, content):
        """True when the reader's answer was cut off and is worth asking again."""
        from ..utils.capture_read import object_cut_off

        return object_cut_off(content)

    @api.model
    def _capture_sheet_vals(self, source):
        """Extra values of a further sheet split off ``source``."""
        return {}

    @api.model
    def _capture_requeue(self, line, reread):
        """The photo is read again (``reread``) or replaced. Extra values for the line."""
        return {}

    @api.model
    def _capture_pinned(self, line):
        """A map pin arrived after the photo was stored."""
        return None

    @api.model
    def _capture_refresh(self, batch):
        """The phone is about to see the card. Tidy what this kind keeps on it."""
        return None

    @api.model
    def _capture_fields(self, line, fields):
        """The reading as the phone shows it. Default: as stored."""
        return fields

    @api.model
    def _capture_row(self, line, fields):
        """Extra keys of the phone row: ``cells`` (text per column) and ``ask`` (choices).

        ``face`` is the opened row, a list of blocks: ``{title}``, ``{label, text}``,
        ``{place: label}``, ``{title, rows: [{label, text}]}`` and
        ``{title, lines: [[qty, text, amount]]}``. Without it, the columns.

        ``share`` (card ``share``): ``name`` and ``amount`` of the files, ``text``
        lines and an optional ``table`` (``head``, ``numeric``, ``rows``).
        Card ``link``: ``drag`` rows go onto another; ``link_to`` is the row it
        sits under; ``link_away`` names the pile its pair is in.
        """
        return {}

    @api.model
    def _capture_link(self, batch, line_id, target_id):
        """One row dropped onto another. ``(line, '')``, or an empty line and why."""
        return batch.env['secretary.scan.batch.line'], 'not_asked'

    @api.model
    def _capture_unlink(self, batch, line_id):
        """Take that drop off. ``(line, '')``, or an empty line and why."""
        return batch.env['secretary.scan.batch.line'], 'not_asked'

    @api.model
    def _capture_sendable(self, lines):
        """Of the rows the phone named, the ones Odoo takes. Default: the read ones."""
        return lines.filtered(lambda row: row.state == 'done')

    @api.model
    def _capture_account(self, line):
        """``open`` while the phone may still change the row; ``draft`` or ``posted`` after."""
        return 'open'

    @api.model
    def _capture_choose(self, line, key, value):
        """The phone picked one of the offered choices. False when the key is not asked."""
        return False

    @api.model
    def _capture_deliver(self, batch, lines):
        """The phone pressed Odoo on these lines. Returns a dict merged into the answer."""
        return {}
