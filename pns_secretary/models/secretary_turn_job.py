# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2025-2026 Patanegra Soft <https://patanegra.com>
"""Walkie turn that lives in the database. The phone request only tails it."""

import json
import logging
import threading
import traceback
from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import AccessError

from ..utils.auth import require_same_user

from ..utils.thread_env import env_manage, is_test_mode, registry_of
from ..utils.web_push import PushGone, send_web_push

_logger = logging.getLogger(__name__)

_LIVE = ('queued', 'running')
_SYSTEM_WRITES = frozenset((
    'state', 'status_text', 'reply', 'reply_speak', 'user_id',
    'pending_json', 'pick_json', 'script_json', 'error', 'crash_trace',
    'started_at', 'finished_at',
))
_HEARTBEAT_SECS = 10.0
_STALE_SECS = 90


class SecretaryTurnJob(models.Model):
    _name = 'secretary.turn.job'
    _description = 'Secretary Turn Job'
    _order = 'id desc'

    user_id = fields.Many2one(
        'res.users', string='User', required=True,
        ondelete='cascade', index=True,
    )
    session_id = fields.Many2one(
        'secretary.session', string='Session', required=True,
        ondelete='cascade', index=True,
    )
    prompt = fields.Text(string='Prompt', required=True)
    state = fields.Selection(
        [
            ('queued', 'Queued'),
            ('running', 'Running'),
            ('done', 'Done'),
            ('error', 'Error'),
            ('cancelled', 'Cancelled'),
        ],
        string='State', default='queued', required=True, index=True,
    )
    status_text = fields.Char(string='Status')
    reply = fields.Text(string='Reply')
    reply_speak = fields.Text(string='Spoken reply')
    pending_json = fields.Text(string='Pending cards')
    pick_json = fields.Text(string='Pick list')
    script_json = fields.Text(string='Walkie script')
    error = fields.Text(string='Error')
    crash_trace = fields.Text(
        string='Crash trace',
        help="Python traceback of the turn that broke, kept on the job so a "
             "'could not answer' can be read from the database instead of "
             "hunting for it in the server log. Never shown to the user.",
    )
    cancel_requested = fields.Boolean(string='Cancel requested', index=True)
    started_at = fields.Datetime(string='Started')
    finished_at = fields.Datetime(string='Finished')

    def _system_write(self):
        return self.env.su or self.env.user._is_superuser()

    @api.model_create_multi
    def create(self, vals_list):
        """A caller names their own queued turn. The result is the system's."""
        if not self._system_write():
            cleaned = []
            for vals in vals_list:
                row = dict(vals)
                for key in _SYSTEM_WRITES:
                    row.pop(key, None)
                row['user_id'] = self.env.uid
                row['state'] = 'queued'
                cleaned.append(row)
            vals_list = cleaned
        return super().create(vals_list)

    def write(self, vals):
        """State and the reply are written by the worker, not by the owner."""
        if not self._system_write() and _SYSTEM_WRITES.intersection(vals):
            raise AccessError(_('The system writes this turn.'))
        return super().write(vals)

    @api.model
    def reclaim_stale(self, user):
        """Mark a dead worker as error. A live job keeps write_date fresh."""
        require_same_user(self.env, user)
        cutoff = fields.Datetime.now() - timedelta(seconds=_STALE_SECS)
        stale = self.sudo().search([
            ('user_id', '=', user.id),
            ('state', 'in', list(_LIVE)),
            ('write_date', '<', cutoff),
        ])
        if not stale:
            return stale
        stale.sudo().write({
            'state': 'error',
            'error': _('The walkie could not answer just now.'),
            'finished_at': fields.Datetime.now(),
        })
        for rec in stale:
            rec._notify_phone()
        return stale

    @api.model
    def _live_domain(self):
        """A turn that is still worth waiting for.

        One whose cancel has already been asked for is not: the worker can
        take a few seconds to notice, and in that gap the corrected sentence
        the user just sent would be answered with the very turn the phone
        dropped, so the fix never reaches the engine.
        """
        return [
            ('state', 'in', list(_LIVE)),
            ('cancel_requested', '=', False),
        ]

    @api.model
    def live_for_user(self, user):
        require_same_user(self.env, user)
        self.reclaim_stale(user)
        return self.sudo().search(
            [('user_id', '=', user.id)] + self._live_domain(),
            order='id desc', limit=1,
        )

    @api.model
    def live_for_session(self, session):
        owner = session.user_id if getattr(session, 'user_id', None) else False
        require_same_user(self.env, owner)
        self.reclaim_stale(session.user_id)
        return self.sudo().search(
            [('session_id', '=', session.id)] + self._live_domain(),
            order='id desc', limit=1,
        )

    def live_payload(self):
        self.ensure_one()
        return {
            'id': self.id,
            'state': self.state,
            'status_text': self.status_text or '',
            'session_id': self.session_id.id,
        }

    def done_payload(self):
        self.ensure_one()
        pending = []
        pick = []
        script = None
        try:
            pending = json.loads(self.pending_json) if self.pending_json else []
        except (ValueError, TypeError):
            pending = []
        try:
            pick = json.loads(self.pick_json) if self.pick_json else []
        except (ValueError, TypeError):
            pick = []
        try:
            raw = json.loads(self.script_json) if self.script_json else None
        except (ValueError, TypeError):
            raw = None
        if isinstance(raw, dict) and raw.get('key') and raw.get('job'):
            script = {'key': raw['key'], 'job': raw['job']}
        if self.state == 'cancelled':
            return {
                'event': 'cancelled',
                'status': 'cancelled',
                'session_id': self.session_id.id,
                'reply': self.reply or '',
                'reply_speak': '',
            }
        if self.state == 'error':
            shown = self.error or self.reply or ''
            return {
                'event': 'error',
                'status': 'error',
                'error': 'engine_error',
                'message': shown,
                'reply': shown,
                'reply_speak': self.reply_speak or '',
                'session_id': self.session_id.id,
                'pending': pending,
                'pick': pick,
            }
        return {
            'event': 'done',
            'status': 'ok',
            'session_id': self.session_id.id,
            'message': self.prompt,
            'reply': self.reply or '',
            'reply_speak': self.reply_speak or '',
            'pending': pending,
            'pick': pick,
            'script': script,
        }

    @api.model
    def enqueue(self, user, session, message, replace_last=False):
        require_same_user(self.env, user)
        if session is not None and getattr(session, 'user_id', None):
            require_same_user(self.env, session.user_id)
        live = self.live_for_user(user)
        if live:
            return live
        session.append_user(message, replace_last=replace_last)
        job = self.sudo().create({
            'user_id': user.id,
            'session_id': session.id,
            'prompt': message,
            'state': 'queued',
        })
        try:
            from ..utils.web_push import vapid_public
            vapid_public(self.env)
        except Exception:
            _logger.debug('Secretary: VAPID ensure on enqueue failed', exc_info=True)
        return job

    def request_cancel(self):
        self.ensure_one()
        if self.state not in _LIVE:
            return False
        self.sudo().write({'cancel_requested': True})
        self.env.cr.commit()
        return True

    def spawn(self):
        self.ensure_one()
        rid = self.id
        dbname = self.env.cr.dbname
        uid = self.env.uid
        context = dict(self.env.context)
        if is_test_mode(self.env):
            self._process()
            return

        def _runner():
            try:
                threading.current_thread().dbname = dbname
            except Exception:
                pass
            try:
                with env_manage():
                    with registry_of(dbname).cursor() as cr:
                        env = api.Environment(cr, uid, context)
                        env['secretary.turn.job'].browse(rid)._process()
            except Exception:
                _logger.exception('Secretary job %s crashed', rid)
                self._record_crash(dbname, uid, context, rid)

        threading.Thread(
            target=_runner, name='secretary-job-%s' % rid, daemon=True,
        ).start()

    @api.model
    def _record_crash(self, dbname, uid, context, rid):
        trace = traceback.format_exc()
        try:
            with env_manage():
                with registry_of(dbname).cursor() as cr:
                    env = api.Environment(cr, uid, context)
                    job = env['secretary.turn.job'].browse(rid)
                    if job.exists() and job.state in _LIVE:
                        job._finish_row(
                            state='error',
                            error=str(_('The walkie could not answer just now.')),
                            trace=trace,
                        )
        except Exception:
            _logger.exception('Secretary job %s crash mark failed', rid)

    def _process(self):
        self.ensure_one()
        from odoo.addons.pns_secretary.controllers.secretary import _iter_turn
        from odoo.addons.pns_secretary.utils.screen_html import screen_html
        from odoo.addons.pns_secretary.utils.speakable import speakable_text

        beat = self._start_heartbeat()
        try:
            self.sudo().write({
                'state': 'running',
                'started_at': fields.Datetime.now(),
            })
            self.env.cr.commit()
            session = self.session_id
            history = session.history_for_engine()
            if (
                history
                and history[-1].get('role') == 'user'
                and history[-1].get('content') == (self.prompt or '').strip()
            ):
                history = history[:-1]
            answer = ''
            cards = []
            pick = []
            script = None
            failed = False
            trace = ''
            for evt in _iter_turn(self.env, self.prompt, history, session):
                if self._cancel_flag():
                    self._finish_row(state='cancelled')
                    return
                if evt.get('event') == 'status':
                    msg = evt.get('message') or ''
                    if msg:
                        self._flush_status(msg)
                    continue
                answer = evt.get('answer') or ''
                cards = evt.get('pending') or []
                pick = evt.get('pick') or []
                script = evt.get('script')
                failed = bool(evt.get('failed'))
                trace = evt.get('trace') or ''
            if self._cancel_flag():
                self._finish_row(state='cancelled')
                return
            if not isinstance(answer, str):
                answer = ''
            if not is_test_mode(self.env):
                self._commit_or_let_go()
            if failed:
                shown = answer or str(_('The walkie could not answer just now.'))
                self._finish_row(
                    state='error',
                    reply=shown,
                    reply_speak=speakable_text(shown),
                    pending=cards,
                    pick=pick,
                    error=shown,
                    trace=trace,
                )
                return
            if not answer and not script:
                answer = str(_('No reply.'))
            spoken = speakable_text(answer)
            reply = screen_html(answer)
            self._finish_row(
                state='done',
                reply=reply,
                reply_speak=spoken,
                pending=cards,
                pick=pick,
                script=script,
                append=True,
                trace=trace,
            )
        except Exception:
            _logger.exception('Secretary job %s failed', self.id)
            self._finish_row(
                state='error',
                error=str(_('The walkie could not answer just now.')),
                trace=traceback.format_exc(),
            )
        finally:
            self._stop_heartbeat(beat)
            if not is_test_mode(self.env):
                try:
                    self.env.cr.rollback()
                except Exception:
                    pass

    def _cancel_flag(self):
        """Has the phone asked to drop this turn? Asked outside the turn.

        The cancel is written by the web thread while this one is mid-turn.
        Reading it on the worker's own cursor reads the snapshot it opened
        before that write, so the answer was always 'no' and the turn ran on
        until its commit collided with the very row it had ignored.
        """
        try:
            with registry_of(self.env.cr.dbname).cursor() as cr:
                cr.execute(
                    'SELECT cancel_requested FROM secretary_turn_job '
                    'WHERE id=%s',
                    (self.id,),
                )
                row = cr.fetchone()
            return bool(row and row[0])
        except Exception:
            _logger.debug('Secretary job %s cancel read failed', self.id)
            return False

    def _commit_or_let_go(self):
        """Save the turn's own writes, and give them up before the answer.

        The session belongs to the phone as well: another sentence sent while
        this turn was closing writes the same rows, and Postgres then refuses
        this commit. The work is done and the reply is in hand, so what gets
        dropped is the history line, never the answer — it is written after
        this on a cursor of its own.
        """
        try:
            self.env.cr.commit()
            return True
        except Exception:
            _logger.warning(
                'Secretary job %s: someone wrote first, dropping this '
                'transaction to keep the answer', self.id, exc_info=True,
            )
            try:
                self.env.cr.rollback()
            except Exception:
                _logger.debug('Secretary job %s rollback failed', self.id)
            return False

    def _flush_status(self, message):
        try:
            with registry_of(self.env.cr.dbname).cursor() as cr:
                cr.execute(
                    'UPDATE secretary_turn_job '
                    'SET status_text=%s, write_date=(now() at time zone \'UTC\') '
                    'WHERE id=%s',
                    (message, self.id),
                )
        except Exception:
            _logger.debug('Secretary job %s status flush failed', self.id)

    def _finish_row(self, state, reply='', reply_speak='', pending=None,
                    pick=None, script=None, error='', append=False, trace=''):
        dbname = self.env.cr.dbname
        # Read on a broken transaction raises: the closing must not need it.
        try:
            uid = self.user_id.id
        except Exception:
            uid = self.env.uid
        context = dict(self.env.context)
        rid = self.id
        with env_manage():
            with registry_of(dbname).cursor() as cr:
                env = api.Environment(cr, uid, context)
                job = env['secretary.turn.job'].browse(rid)
                if not job.exists():
                    return
                if job.state not in _LIVE and state != job.state:
                    return
                job.sudo().write({
                    'state': state,
                    'reply': reply or False,
                    'reply_speak': reply_speak or False,
                    'pending_json': json.dumps(pending or [], ensure_ascii=False),
                    'pick_json': json.dumps(pick or [], ensure_ascii=False),
                    'script_json': json.dumps(script or {}, ensure_ascii=False),
                    'error': error or False,
                    'crash_trace': trace or False,
                    'finished_at': fields.Datetime.now(),
                })
                if append and state == 'done' and reply:
                    job.session_id.append_assistant(reply, speak=reply_speak)
                job._notify_phone()

    def _start_heartbeat(self):
        if is_test_mode(self.env):
            return None
        stop = threading.Event()
        rid = self.id
        dbname = self.env.cr.dbname

        def _beat():
            while not stop.wait(_HEARTBEAT_SECS):
                try:
                    with registry_of(dbname).cursor() as cr:
                        cr.execute(
                            'UPDATE secretary_turn_job '
                            'SET write_date=(now() at time zone \'UTC\') '
                            'WHERE id=%s',
                            (rid,),
                        )
                except Exception:
                    _logger.debug(
                        'Secretary job %s heartbeat failed', rid, exc_info=True,
                    )

        thread = threading.Thread(
            target=_beat, name='secretary-beat-%s' % rid, daemon=True,
        )
        thread.start()
        return (stop, thread)

    @staticmethod
    def _stop_heartbeat(beat):
        if not beat:
            return
        stop, thread = beat
        try:
            stop.set()
            thread.join(timeout=_HEARTBEAT_SECS + 2)
        except Exception:
            pass

    def _pending_count(self):
        try:
            items = self.env['ai.safe.operation'].pending_card_payloads(
                mint_token=False,
            )
            return len(items or [])
        except Exception:
            return 0

    def _notify_phone(self):
        self.ensure_one()
        pending_n = self._pending_count()
        title = _('Secretary')
        sound = '/secretary/sounds/notification.mp3'
        try:
            from ..utils.branding import read_branding
            from ..utils.sounds import notification_sound_url
            brand = read_branding(self.env)
            title = brand.get('name') or title
            sound = notification_sound_url(brand.get('version'))
        except Exception:
            pass
        if self.state == 'done':
            body = ''
        elif self.state == 'cancelled':
            return
        else:
            body = _('The walkie could not answer just now.')
        payload = {
            'title': title,
            'body': body,
            'pending_n': pending_n,
            'job_id': self.id,
            'sound': sound,
        }
        rows = self.env['secretary.push.subscription'].sudo().search([
            ('user_id', '=', self.user_id.id),
        ])
        if not rows:
            _logger.warning(
                'Secretary: job %s finished with no push subscription',
                self.id,
            )
            return
        for row in rows:
            try:
                send_web_push(
                    self.env, row.endpoint, row.p256dh, row.auth, payload,
                )
            except PushGone:
                row.unlink()
            except Exception:
                _logger.warning(
                    'Secretary: push to %s failed', row.id, exc_info=True,
                )
