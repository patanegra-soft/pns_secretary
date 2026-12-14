# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""A pile of photos of one capture kind, read one after another, beside the chat turn."""

import json
import logging
import re
import threading
from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import AccessError

from odoo.addons.pns_base.utils.compat import ODOO_VERSION

from ..utils.auth import require_same_user

from ..utils.thread_env import env_manage, is_test_mode, registry_of

_logger = logging.getLogger(__name__)

_BATCH_LOCK = threading.Lock()
_BATCH_THREADS = set()
_BATCH_AGAIN = set()
_WHERE_TRIED = set()
_PLACE_QUERY = re.compile(r'query=(-?\d+(?:\.\d+)?),(-?\d+(?:\.\d+)?)')


class SecretaryScanBatch(models.Model):
    _name = 'secretary.scan.batch'
    _description = 'Secretary Scan Batch'
    _order = 'id desc'

    user_id = fields.Many2one(
        'res.users', string='User', required=True,
        ondelete='cascade', index=True,
    )
    session_id = fields.Many2one(
        'secretary.session', string='Session',
        ondelete='cascade', index=True,
    )
    state = fields.Selection(
        [('open', 'Open'), ('done', 'Done')],
        string='State', default='open', required=True, index=True,
    )
    line_ids = fields.One2many(
        'secretary.scan.batch.line', 'batch_id', string='Photos',
    )
    capture_kind = fields.Char(
        string='Capture kind', required=True, index=True,
        help='The code of the capture kind this card is. Its model reads, '
             'paints and sends the photos.',
    )
    client_ip = fields.Char(string='Client IP')
    delivered_sig = fields.Char(
        string='Last sent mark',
        help='The phone\'s mark of the pile the last time it was sent. '
             'A different pile clears the mark.',
    )

    @api.model
    def open_for(self, user, session, kind):
        """A new card of this kind. Empty when there is no kind, or it is not here or not this user's."""
        require_same_user(self.env, user)
        if session is not None and getattr(session, 'user_id', None):
            require_same_user(self.env, session.user_id)
        if not kind:
            return self.browse()
        from .secretary_capture import capture_models

        model = capture_models(self.env).get(kind)
        if model is None or not model._capture_offered(user):
            return self.browse()
        return self.sudo().create({
            'user_id': user.id,
            'session_id': session.id if session else False,
            'state': 'open',
            'capture_kind': kind,
        })

    def _capture_model(self):
        """The model of this card's kind. None when its addon is gone."""
        self.ensure_one()
        from .secretary_capture import capture_models

        return capture_models(self.env).get(self.capture_kind)

    def mine(self, user):
        self.ensure_one()
        require_same_user(self.env, user)
        if self.user_id.id != user.id:
            return self.browse()
        return self

    def _line_for_attempt(self, attempt):
        """The row already stored for this send. Empty when it is new."""
        self.ensure_one()
        token = (attempt or '').strip()
        if not token:
            return self.env['secretary.scan.batch.line']
        return self.env['secretary.scan.batch.line'].sudo().search([
            ('batch_id', '=', self.id),
            ('attempt', '=', token),
        ], limit=1)

    def _require_owner(self):
        """RPC can name this pile. Only its user, or the system, may pass.

        The HTTP door already holds a sudo recordset after ``mine``.
        ``sudo()`` skips the record rule, so the check has to happen
        before it.
        """
        if self.env.su or self.env.user._is_superuser():
            return
        for rec in self:
            if rec.user_id.id != self.env.uid:
                raise AccessError(_(
                    'Only the owner can open this Secretary row.'
                ))

    def add_line(self, image, place=None, attempt=None):
        self.ensure_one()
        self._require_owner()
        # The same send, arriving twice, is the same photo. A second read
        # would spend the model again on a picture we already have.
        held = self._line_for_attempt(attempt)
        if held:
            return held
        # After the last row, not after however many are left. A slip that
        # moved under its expense, or a row that was deleted, must not
        # open a hole the new photo falls into.
        seqs = [row.sequence or 0 for row in self.line_ids]
        seq = (max(seqs) if seqs else 0) + 1
        vals = {
            'batch_id': self.id,
            'sequence': seq,
            'state': 'queued',
            'image': image,
        }
        token = (attempt or '').strip()
        if token:
            vals['attempt'] = token
        try:
            from psycopg2 import IntegrityError
        except ImportError:
            IntegrityError = None
        try:
            with self.env.cr.savepoint():
                line = self.env['secretary.scan.batch.line'].sudo().create(vals)
        except Exception as exc:
            if not token or IntegrityError is None or not isinstance(exc, IntegrityError):
                raise
            held = self._line_for_attempt(token)
            if held:
                return held
            raise
        # The number is the row Odoo just inserted. A later photo or note
        # of this line cites it. It is not worked out from what was read.
        if not line.scan_no:
            line.write({'scan_no': line.id})
        if place:
            line.pin_place(place[0], place[1])
        return line

    def pin_later(self, line_id, lat, lng):
        """A fix that arrived after the photo was stored.

        The row keeps the pin it already has. Its kind hears about the new one.
        """
        self.ensure_one()
        self._require_owner()
        line = self._line_of(line_id)
        if not line or line._billed() or line._place_attachment():
            return line
        line.pin_place(lat, lng)
        model = self._capture_model()
        if line._place_attachment() and model is not None:
            model.sudo()._capture_pinned(line)
        return line

    def last_place_line(self):
        """The latest photo that has a map pin. Empty when the pile has none."""
        self.ensure_one()
        found = self.env['secretary.scan.batch.line']
        for line in self.line_ids.sorted('sequence'):
            att = line._place_attachment()
            if att and att.url:
                found = line
        return found

    def _read_is_stale(self, line, cutoff):
        stamp = line.write_date
        if isinstance(stamp, str):
            stamp = fields.Datetime.from_string(stamp)
        return not stamp or stamp < cutoff

    def _write_now(self, records, vals):
        """Write, but do not wait if a read still holds the row.

        A model call that never returns must not freeze delete, cancel
        or the status poll. Three seconds, then the phone tries again.
        """
        try:
            self.env.cr.execute("SET LOCAL lock_timeout = '3s'")
            records.sudo().write(vals)
            return True
        except Exception:
            _logger.warning(
                'Secretary batch %s write waited on a read', self.ids,
                exc_info=True,
            )
            try:
                self.env.cr.rollback()
            except Exception:
                _logger.exception('Secretary batch %s rollback after a wait', self.ids)
            return False

    def _bury_reads(self, lines):
        """The read did not finish. A late answer sees the new token and stops."""
        if not lines:
            return True
        try:
            self.env.cr.execute("SET LOCAL lock_timeout = '3s'")
            for line in lines:
                line.sudo().write({
                    'state': 'error',
                    'error': 'The reading could not be saved.',
                    'read_token': (line.read_token or 0) + 1,
                })
            return True
        except Exception:
            _logger.warning(
                'Secretary batch %s could not close a stuck read', self.ids,
                exc_info=True,
            )
            try:
                self.env.cr.rollback()
            except Exception:
                _logger.exception(
                    'Secretary batch %s rollback after a stuck read', self.ids,
                )
            return False

    def _close_stuck_reads(self):
        """A read past three minutes becomes an error the phone can retry.

        The model can keep this process inside the call for as long as
        bytes keep arriving. The row still leaves Reading: the token
        moves, and the late answer does not put it back.
        A photo left queued, with nobody reading this pile, is the same.
        """
        self.ensure_one()
        now = fields.Datetime.now()
        if isinstance(now, str):
            now = fields.Datetime.from_string(now)
        cutoff = now - timedelta(seconds=180)
        alive = self.id in _BATCH_THREADS
        running = self.line_ids.filtered(lambda row: row.state == 'running')
        stuck = self.env['secretary.scan.batch.line']
        for line in running:
            if self._read_is_stale(line, cutoff):
                stuck |= line
        # A young running row means a read is underway. Queued photos
        # behind it stay. With no thread and no young read, a queued
        # photo nobody claimed is abandoned.
        if not alive and not (running - stuck):
            for line in self.line_ids:
                if line.state == 'queued' and self._read_is_stale(line, cutoff):
                    stuck |= line
        if not stuck:
            return
        if not self._bury_reads(stuck):
            return
        self.env.cr.commit()

    def phone_payload(self, api_key):
        self.ensure_one()
        self._require_owner()
        self._close_stuck_reads()
        model = self._capture_model()
        if model is not None:
            model.sudo()._capture_refresh(self)
        self._ensure_where()
        lines = self.line_ids.sorted('sequence')
        if lines and all(line.state in ('done', 'error') for line in lines):
            if self.state != 'done':
                self.sudo().write({'state': 'done'})
        return {
            'batch_id': self.id,
            'state': self.state,
            'delivered_sig': self.delivered_sig or '',
            'capture': model._capture_card() if model is not None else {
                'code': self.capture_kind, 'label': self.capture_kind, 'columns': [],
                'ready': '',
            },
            'lines': [line.phone_row(api_key) for line in lines],
        }

    def _ensure_where(self):
        """Ask for the postal code once, off the request, so the photo stays fast."""
        self.ensure_one()
        if is_test_mode(self.env) or self.id in _WHERE_TRIED or 'geo.service' not in self.env:
            return
        pending = False
        for line in self.line_ids:
            att = line._place_attachment()
            if att and att.url and not (att.description or '').strip():
                pending = True
                break
        _WHERE_TRIED.add(self.id)
        if not pending:
            return
        rid = self.id
        dbname = self.env.cr.dbname
        uid = self.env.uid
        context = dict(self.env.context)

        def _run():
            try:
                with env_manage():
                    with registry_of(dbname).cursor() as cr:
                        env = api.Environment(cr, uid, context)
                        env['secretary.scan.batch'].browse(rid)._write_where()
                        cr.commit()
            except Exception:
                _logger.exception('Secretary batch %s place', rid)

        threading.Thread(
            target=_run, name='secretary-where-%s' % rid, daemon=True,
        ).start()

    def _write_where(self):
        """Postal code and city on each photo link, when Geo is installed. One lookup per spot."""
        self.ensure_one()
        if 'geo.service' not in self.env:
            return
        Geo = self.env['geo.service']
        seen = {}
        Att = self.env['ir.attachment'].sudo()
        for line in self.line_ids.sorted('sequence'):
            att = line._place_attachment()
            if not att or not att.url or (att.description or '').strip():
                continue
            match = _PLACE_QUERY.search(att.url)
            if not match:
                continue
            key = (
                round(float(match.group(1)), 3),
                round(float(match.group(2)), 3),
            )
            if key not in seen:
                seen[key] = Geo.reverse_postal_city(match.group(1), match.group(2)) or ''
            if not seen[key]:
                continue
            Att.browse(att.id).write({'description': seen[key]})

    def _stamp_ip(self):
        """The phone that queued this read. The reader thread has no request."""
        self.ensure_one()
        try:
            from odoo.addons.pns_ai_mcp.utils.mcp_logging import normalize_remote_ip
            ip = normalize_remote_ip(None)
        except Exception:
            ip = None
        if ip and (self.client_ip or '') != ip:
            self.sudo().write({'client_ip': ip})

    def kick(self):
        """Start the reader thread once. Later photos join the same queue."""
        self.ensure_one()
        self._require_owner()
        self._stamp_ip()
        if self.client_ip:
            self.env.cr.commit()
        with _BATCH_LOCK:
            if self.id in _BATCH_THREADS:
                _BATCH_AGAIN.add(self.id)
                return
            _BATCH_THREADS.add(self.id)
        if is_test_mode(self.env):
            try:
                while self._drain():
                    pass
            finally:
                with _BATCH_LOCK:
                    _BATCH_THREADS.discard(self.id)
                    _BATCH_AGAIN.discard(self.id)
            return
        rid = self.id
        dbname = self.env.cr.dbname
        uid = self.env.uid
        context = dict(self.env.context)

        def _runner():
            try:
                threading.current_thread().dbname = dbname
            except Exception:
                pass
            try:
                while True:
                    try:
                        with env_manage():
                            with registry_of(dbname).cursor() as cr:
                                env = api.Environment(cr, uid, context)
                                more = env['secretary.scan.batch'].browse(
                                    rid,
                                )._drain()
                    except Exception:
                        _logger.exception('Secretary batch %s crashed', rid)
                        try:
                            with registry_of(dbname).cursor() as cr:
                                env = api.Environment(cr, uid, context)
                                stuck = env['secretary.scan.batch.line'].sudo().search([
                                    ('batch_id', '=', rid),
                                    ('state', '=', 'running'),
                                ])
                                if stuck:
                                    env['secretary.scan.batch'].browse(
                                        rid,
                                    )._bury_reads(stuck)
                                cr.commit()
                        except Exception:
                            _logger.exception(
                                'Secretary batch %s could not close a stuck row',
                                rid,
                            )
                        more = False
                    with _BATCH_LOCK:
                        if more or rid in _BATCH_AGAIN:
                            _BATCH_AGAIN.discard(rid)
                            continue
                        _BATCH_THREADS.discard(rid)
                        return
            finally:
                with _BATCH_LOCK:
                    _BATCH_THREADS.discard(rid)

        threading.Thread(
            target=_runner, name='secretary-batch-%s' % rid, daemon=True,
        ).start()

    def _claim_next(self):
        """One queued row, taken only here. Other workers skip it.

        ``_BATCH_THREADS`` is per process. Two HTTP workers can both kick
        the same pile; without a DB claim they would both read the same
        photo and the slower error would overwrite a good ``done``.
        """
        self.ensure_one()
        Line = self.env['secretary.scan.batch.line'].sudo()
        line = Line.search([
            ('batch_id', '=', self.id),
            ('state', '=', 'queued'),
        ], order='sequence, id', limit=1)
        if not line:
            return Line.browse()
        self.env.cr.execute(
            """
            UPDATE secretary_scan_batch_line
               SET state = 'running',
                   write_date = (now() at time zone 'utc')
             WHERE id = %s
               AND state = 'queued'
         RETURNING id
            """,
            (line.id,),
        )
        claimed = self.env.cr.fetchone()
        if not claimed:
            return Line.browse()
        try:
            line.invalidate_recordset()
        except AttributeError:
            line.invalidate_cache()
        return Line.browse(claimed[0])

    def _drain(self):
        """Read queued photos one by one. A failure does not stop the rest."""
        self.ensure_one()
        from ..utils.image_read import read_image

        model = self._capture_model()
        message = model._capture_message() if model is not None else ''
        unfinished = model._capture_unfinished if model is not None else None
        while True:
            # A commit that waits on another read must not pin the row
            # for the whole model call. Fifteen seconds, then this
            # attempt ends and the phone can delete or read again.
            try:
                self.env.cr.execute("SET LOCAL lock_timeout = '15s'")
            except Exception:
                _logger.exception('Secretary batch %s lock timeout', self.id)
            line = self._claim_next()
            if not line:
                break
            line_id = line.id
            image = line.image
            token = line.read_token or 0
            # The network call must not keep this row locked. A voice
            # note arrives on another request and only stores its text.
            self.env.cr.commit()
            self.env.cr.rollback()
            content, err = read_image(
                self.env, message, [image],
                remote_ip=self.client_ip or '',
                unfinished=unfinished,
            )
            # The call is over. Save on a cursor that did not sit through it,
            # then drop this one so the next photo is not waiting on it.
            self.env.cr.rollback()
            self._save_fresh(line_id, token, content, err)
            self._forget_lines()
        waiting = self.env['secretary.scan.batch.line'].sudo().search([
            ('batch_id', '=', self.id),
            ('state', 'in', ('queued', 'running')),
        ])
        queued = waiting.filtered(lambda row: row.state == 'queued')
        if queued:
            return True
        # Another HTTP worker may still own a "running" row. Marking every
        # running row error here made that worker's later _save_read drop a
        # good read (state != 'running'). Only close rows stuck past the
        # read budget; leave fresh ones alone.
        stuck = waiting.filtered(lambda row: row.state == 'running')
        if stuck:
            now = fields.Datetime.now()
            if isinstance(now, str):
                now = fields.Datetime.from_string(now)
            cutoff = now - timedelta(seconds=180)

            def _stale(row):
                stamp = row.write_date
                if not stamp:
                    return True
                if isinstance(stamp, str):
                    stamp = fields.Datetime.from_string(stamp)
                return stamp < cutoff

            stale = stuck.filtered(_stale)
            if stale:
                if not self._bury_reads(stale):
                    return False
                self.env.cr.commit()
            if stuck - stale:
                return False
        self.sudo().write({'state': 'done'})
        self.env.cr.commit()
        return False

    def _forget_lines(self):
        """The save used another cursor. This one must not keep the old state."""
        lines = self.env['secretary.scan.batch.line']
        try:
            lines.invalidate_model()
        except AttributeError:
            lines.invalidate_cache()

    def _save_fresh(self, line_id, token, content, err):
        """Write the answer on a new cursor, before anything else uses it."""
        dbname = self.env.cr.dbname
        uid = self.env.uid
        context = dict(self.env.context)
        with registry_of(dbname).cursor() as cr:
            env = api.Environment(cr, uid, context)
            env['secretary.scan.batch'].browse(self.id)._save_read(
                line_id, token, content, err,
            )
            cr.commit()

    def _save_read(self, line_id, token, content, err):
        """Write the photo result. A newer photo of this row wins.

        The first whole sheet stays on this row. Each further sheet of the
        same photo is its own row, so a card slip can pair with the expense.
        """
        line = self.env['secretary.scan.batch.line'].sudo().browse(line_id)
        try:
            line.invalidate_recordset()
        except AttributeError:
            line.invalidate_cache()
        line = line.exists()
        if not line or (line.read_token or 0) != token:
            return
        # Still ours. A sibling worker's late error must not bury a done
        # row, and a reread that re-queued must not be overwritten.
        if line.state != 'running':
            return
        if err and not content:
            line.write({
                'state': 'error',
                'error': err,
            })
            return
        model = self._capture_model()
        if model is None:
            line.write({'state': 'error', 'error': 'unknown capture kind'})
            return
        model._capture_save(line, content)

    def _capture_sheets(self, line, readings):
        """``[(kind, fields), …]`` of one photo: the first on this row, each further its own row.

        The reading stays on the pile. Odoo changes only when the phone
        presses Odoo.
        """
        kind, fields = readings[0] if readings else ('', {})
        if not isinstance(fields, dict):
            fields = {}
        fields = self._sheet_fields(line, fields)
        line.write({
            'state': 'done',
            'kind': kind or False,
            'fields_json': json.dumps(fields, ensure_ascii=False),
            'error': False,
        })
        if not line.born_from_id:
            self._store_sheets(line, readings)

    def _sheet_fields(self, line, fields):
        """The printed facts, plus the spoken note when this photo has one."""
        data = dict(fields or {})
        data.pop('nota', None)
        said = (line.note or '').strip()
        if said:
            data['nota'] = said
        return data

    def _store_sheets(self, line, readings):
        """One row per sheet after the first. A billed copy stays."""
        Line = self.env['secretary.scan.batch.line'].sudo()
        copies = Line.search([
            ('born_from_id', '=', line.id),
        ], order='sequence, id')
        extras = list(readings[1:])
        open_rows = copies.filtered(lambda row: not row._billed())
        billed = len(copies) - len(open_rows)
        need = max(0, len(extras) - billed)
        pending = extras[billed:billed + need]
        kept = open_rows[:need]
        spare = open_rows[need:]
        for row, (kind, fields) in zip(kept, pending):
            self._fill_sheet(line, row, kind, fields)
        seqs = [row.sequence or 0 for row in line.batch_id.line_ids]
        seq = max(seqs) if seqs else 0
        for kind, fields in pending[len(kept):]:
            seq += 1
            self._make_sheet(line, kind, fields, seq)
        if spare:
            spare.unlink()

    def _sheet_extra(self, source):
        model = self._capture_model()
        return (model.sudo()._capture_sheet_vals(source) or {}) if model is not None else {}

    def _fill_sheet(self, source, row, kind, fields):
        """A new reading of a sheet that already has a row."""
        row.sudo().write(dict(self._sheet_extra(source), **{
            'state': 'done',
            'kind': kind or False,
            'fields_json': json.dumps(
                self._sheet_fields(source, fields), ensure_ascii=False,
            ),
            'image': source.image,
            'note': source.note or False,
            'error': False,
        }))
        self._copy_pin(source, row)

    def _make_sheet(self, source, kind, fields, sequence):
        """A further sheet of this photo. Same picture, note and pin."""
        row = self.env['secretary.scan.batch.line'].sudo().create(dict(self._sheet_extra(source), **{
            'batch_id': source.batch_id.id,
            'sequence': sequence,
            'state': 'done',
            'image': source.image,
            'note': source.note or False,
            'kind': kind or False,
            'fields_json': json.dumps(
                self._sheet_fields(source, fields), ensure_ascii=False,
            ),
            'born_from_id': source.id,
            'error': False,
        }))
        if not row.scan_no:
            row.write({'scan_no': row.id})
        self._copy_pin(source, row)
        return row

    def _copy_pin(self, source, dest):
        """The sheets of one photo were taken in the same place."""
        pin = source.capture_ll()
        dest.drop_place()
        if pin:
            dest.pin_place(pin[0], pin[1])

    def _line_of(self, line_id):
        self.ensure_one()
        try:
            want = int(line_id or 0)
        except (TypeError, ValueError):
            want = 0
        if not want:
            return self.env['secretary.scan.batch.line']
        return self.line_ids.filtered(lambda row: row.id == want)[:1]

    def turn_shot(self, line_id, image):
        """Store this photo already turned. The reading is not started again."""
        self.ensure_one()
        self._require_owner()
        line = self._line_of(line_id)
        if not line or line._billed() or not (image or '').strip():
            return self.env['secretary.scan.batch.line']
        line.sudo().write({'image': image})
        return line

    def replace_shot(self, line_id, image, place=None):
        """One new photo for this row. The note stays; the reading starts again."""
        self.ensure_one()
        self._require_owner()
        line = self._line_of(line_id)
        if not line or line._billed() or not (image or '').strip():
            return self.env['secretary.scan.batch.line']
        # A new picture is its own photo. It is no longer a sheet of another.
        line.sudo().write({'image': image, 'born_from_id': False})
        line.drop_place()
        _WHERE_TRIED.discard(self.id)
        if place:
            line.pin_place(place[0], place[1])
        return self._queue_line(line)

    def _queue_line(self, line, reread=False):
        """Read this photo again. The spoken note stays.

        ``reread``: the same picture. Otherwise the phone sent a new one.
        """
        model = self._capture_model()
        extra = (model.sudo()._capture_requeue(line, reread) or {}) if model is not None else {}
        if not self._write_now(line, dict(extra, **{
            'state': 'queued',
            'kind': False,
            'fields_json': False,
            'error': False,
            'read_token': (line.read_token or 0) + 1,
        })):
            return self.env['secretary.scan.batch.line']
        if self.state != 'open' and not self._write_now(self, {'state': 'open'}):
            return self.env['secretary.scan.batch.line']
        return line

    def reread_line(self, line_id, _seen=None):
        """Queue the same photo again. The picture stays; the reading goes.

        A sheet split off that photo is not read on its own. The photo it
        came from is read, and the sheets are written again.
        """
        self.ensure_one()
        self._require_owner()
        line = self._line_of(line_id)
        if not line or line._billed() or not (line.image or '').strip():
            return self.env['secretary.scan.batch.line']
        seen = _seen or set()
        if line.id in seen:
            return self.env['secretary.scan.batch.line']
        seen.add(line.id)
        source = line.born_from_id
        if source and source.batch_id == self:
            return self.reread_line(source.id, seen)
        return self._queue_line(line, reread=True)

    def cancel_line(self, line_id):
        """Drop a read that is still going. The photo and the note stay."""
        self.ensure_one()
        self._require_owner()
        line = self._line_of(line_id)
        if not line or line.state not in ('queued', 'running'):
            return self.env['secretary.scan.batch.line']
        if not self._write_now(line, {
            'state': 'error',
            'error': 'cancelled',
            'read_token': (line.read_token or 0) + 1,
        }):
            return self.env['secretary.scan.batch.line']
        return line

    def cancel_lines(self, line_ids):
        self.ensure_one()
        self._require_owner()
        found = self.env['secretary.scan.batch.line']
        for raw in line_ids or []:
            line = self.cancel_line(raw)
            if line:
                found |= line
        return found

    def drop_line(self, line_id):
        """Remove one photo and its reading. The pile stays if others remain.

        The row it was paired with stays. It is simply no longer paired.
        The facturable stays until the phone presses Odoo.
        """
        self.ensure_one()
        self._require_owner()
        line = self._line_of(line_id)
        if not line or line._billed():
            return False
        try:
            self.env.cr.execute("SET LOCAL lock_timeout = '3s'")
            line.sudo().unlink()
        except Exception:
            _logger.warning(
                'Secretary batch %s could not drop a photo', self.id,
                exc_info=True,
            )
            try:
                self.env.cr.rollback()
            except Exception:
                _logger.exception('Secretary batch %s rollback after a drop', self.id)
            return False
        return True

    def reread_lines(self, line_ids):
        """Queue several stored photos. One kick reads them all."""
        self.ensure_one()
        self._require_owner()
        found = self.env['secretary.scan.batch.line']
        for raw in line_ids or []:
            line = self.reread_line(raw)
            if line:
                found |= line
        return found

    def drop_lines(self, line_ids):
        """Remove several photos. Returns how many went."""
        self.ensure_one()
        self._require_owner()
        gone = 0
        for raw in line_ids or []:
            if self.drop_line(raw):
                gone += 1
        return gone

    def _write_note(self, line, said):
        """The spoken note only. Photo fields stay as they are."""
        try:
            stored = json.loads(line.fields_json or '{}')
        except (ValueError, TypeError):
            stored = {}
        if not isinstance(stored, dict):
            stored = {}
        if said:
            stored['nota'] = said
        else:
            stored.pop('nota', None)
        # A read in flight owns the fields. The note is only the text;
        # the reader copies it in when it saves. Rewriting the fields
        # here would wipe the reading, or wait on its lock forever.
        if line.state in ('queued', 'running'):
            line.sudo().write({'note': said or False})
            return line
        line.sudo().write({
            'note': said or False,
            'fields_json': json.dumps(stored, ensure_ascii=False),
        })
        return line

    def add_note(self, line_id, text):
        """Store the spoken note. The photo is not read again.

        An empty text only clears the note.
        """
        self.ensure_one()
        self._require_owner()
        line = self._line_of(line_id)
        if not line or line._billed():
            return self.env['secretary.scan.batch.line']
        from ..utils.open_text import shout

        said = shout(self.env, (text or '').strip())
        if not said:
            if not (line.note or '').strip():
                return self.env['secretary.scan.batch.line']
            return self._write_note(line, '')
        prev = (line.note or '').strip()
        return self._write_note(line, (prev + '\n' + said).strip() if prev else said)


class SecretaryScanBatchLine(models.Model):
    _name = 'secretary.scan.batch.line'
    _description = 'Secretary Scan Batch Line'
    _order = 'sequence, id'

    batch_id = fields.Many2one(
        'secretary.scan.batch', string='Batch', required=True,
        ondelete='cascade', index=True,
    )
    sequence = fields.Integer(string='Sequence', default=1)
    state = fields.Selection(
        [
            ('queued', 'Queued'),
            ('running', 'Running'),
            ('done', 'Done'),
            ('error', 'Error'),
        ],
        string='State', default='queued', required=True, index=True,
    )
    read_token = fields.Integer(string='Read token', default=0)
    attempt = fields.Char(
        string='Send attempt', index=True, copy=False,
        help='The phone\'s id for one send of this photo. The same id '
             'again is this row, not a second reading.',
    )
    track_id = fields.Integer(
        string='Tracking', index=True, copy=False,
        help='The billable row this photo belongs to. Empty until the '
             'first send. Later sends update that row.',
    )
    scan_no = fields.Integer(
        string='Scan', index=True, copy=False,
        help='Given by Odoo when the photo first arrives. A new photo of '
             'this row, or a note, cites this number. It is not computed '
             'from what the photo says.',
    )
    pay_for_id = fields.Many2one(
        'secretary.scan.batch.line', string='Pays for',
        ondelete='set null', index=True,
        help='On a card-terminal slip: the expense line it pays. Empty '
             'until the amount, the day and the time single one out, or '
             'somebody drags it there.',
    )
    born_from_id = fields.Many2one(
        'secretary.scan.batch.line', string='Split from',
        ondelete='set null', index=True, copy=False,
        help='Another sheet of that photo. Empty on the photo the phone sent.',
    )
    pay_held = fields.Boolean(
        string='Left unlinked',
        help='Somebody took the link off. A new reading of this slip may '
             'pair it again. The same reading does not put it back.',
    )
    image = fields.Text(string='Photo')
    note = fields.Text(string='Spoken note')
    kind = fields.Char(string='Kind')
    fields_json = fields.Text(string='Fields')
    error = fields.Text(string='Error')
    account_state = fields.Selection(
        [
            ('open', 'Open'),
            ('draft', 'Draft'),
            ('posted', 'Posted'),
        ],
        string='Account state',
    )

    if ODOO_VERSION >= 19:
        _attempt_batch_uniq = models.Constraint(
            'unique(batch_id, attempt)',
            'This photo was already received.',
        )
    else:
        _sql_constraints = [
            (
                'attempt_batch_uniq',
                'unique(batch_id, attempt)',
                'This photo was already received.',
            ),
        ]

    def _account_of(self):
        """open, draft or posted.

        A linked slip follows the expense it pays. An orphan slip is its
        own billable.
        """
        self.ensure_one()
        model = self.batch_id._capture_model()
        if model is None:
            return 'open'
        return model.sudo()._capture_account(self)

    def _billed(self):
        """A bill already exists. The phone may look, not rewrite."""
        self.ensure_one()
        return self._account_of() != 'open'

    def _place_attachment(self):
        self.ensure_one()
        return self.env['ir.attachment'].sudo().search([
            ('res_model', '=', self._name),
            ('res_id', '=', self.id),
            ('type', '=', 'url'),
            ('res_field', '=', False),
        ], limit=1)

    def _require_owner(self):
        """RPC can name this photo. Only the pile's user, or the system, may pass."""
        if self.env.su or self.env.user._is_superuser():
            return
        for rec in self:
            if rec.batch_id.user_id.id != self.env.uid:
                raise AccessError(_(
                    'Only the owner can open this Secretary row.'
                ))

    def drop_place(self):
        """This photo has one pin. A new shot starts with none."""
        self.ensure_one()
        self._require_owner()
        found = self.env['ir.attachment'].sudo().search([
            ('res_model', '=', self._name),
            ('res_id', '=', self.id),
            ('type', '=', 'url'),
            ('res_field', '=', False),
        ])
        if found:
            found.unlink()

    def capture_ll(self):
        """``(lat, lng)`` of this photo's pin, or nothing."""
        self.ensure_one()
        self._require_owner()
        att = self._place_attachment()
        url = (att.url or '') if att else ''
        if 'query=' not in url:
            return None
        query = url.split('query=', 1)[1].split('&', 1)[0]
        parts = query.split(',')
        if len(parts) != 2:
            return None
        try:
            lat = float(parts[0])
            lng = float(parts[1])
        except ValueError:
            return None
        if not (-90.0 <= lat <= 90.0 and -180.0 <= lng <= 180.0):
            return None
        return lat, lng

    def _scan_day(self):
        """``YYYY-MM-DD`` this photo arrived, in the pile owner's time zone."""
        self.ensure_one()
        if not self.create_date:
            return ''
        tz = self.batch_id.user_id.tz or self.env.context.get('tz') or 'UTC'
        stamp = fields.Datetime.context_timestamp(
            self.with_context(tz=tz), self.create_date,
        )
        return stamp.date().isoformat()

    def pin_place(self, lat, lng):
        """The place of this photo, as a map link. No file in the filestore."""
        self.ensure_one()
        self._require_owner()
        try:
            lat = float(lat)
            lng = float(lng)
        except (TypeError, ValueError):
            return
        if not (-90.0 <= lat <= 90.0 and -180.0 <= lng <= 180.0):
            return
        url = 'https://www.google.com/maps/search/?api=1&query=%s,%s' % (
            lat, lng,
        )
        self.drop_place()
        self.env['ir.attachment'].sudo().create({
            'name': _('Capture location'),
            'type': 'url',
            'url': url,
            'mimetype': 'text/html',
            'res_model': self._name,
            'res_id': self.id,
        })

    def _reading(self):
        """The stored reading, or empty."""
        self.ensure_one()
        try:
            fields = json.loads(self.fields_json or '{}')
        except (ValueError, TypeError):
            return {}
        return fields if isinstance(fields, dict) else {}

    def phone_row(self, api_key):
        self.ensure_one()
        self._require_owner()
        model = self.batch_id._capture_model()
        fields = self._reading()
        if model is not None:
            fields = model.sudo()._capture_fields(self, fields)
        said = (self.note or '').strip()
        if said:
            fields['nota'] = said
        if not self.scan_no:
            self.sudo().write({'scan_no': self.id})
        thumb = ''
        if self.image:
            # The photo's own checksum: a send writes on the row, and a new
            # date would make the phone reload a picture that did not change.
            import zlib

            stamp = '%08x' % (zlib.adler32(self.image.encode('utf-8')) & 0xffffffff)
            # The key stays in the POST header. The query is only the checksum.
            thumb = '/secretary/batch/%s/line/%s?v=%s' % (
                self.batch_id.id, self.id, stamp,
            )
        place = ''
        where = ''
        att = self._place_attachment()
        if att and att.url:
            place = att.url
            where = (att.description or '').strip()
        extra = (model.sudo()._capture_row(self, fields) or {}) if model is not None else {}
        return dict(extra, **{
            'id': self.id,
            'place': place,
            'where': where,
            'scan_no': self.scan_no or self.id,
            'track_id': self.track_id or 0,
            'account': self._account_of(),
            'state': self.state,
            'kind': self.kind or '',
            'fields': fields,
            'thumb': thumb,
            'error': self.error or '',
            'attempt': self.attempt or '',
        })
