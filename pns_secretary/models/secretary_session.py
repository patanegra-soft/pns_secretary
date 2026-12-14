# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2025-2026 Patanegra Soft <https://patanegra.com>
"""secretary.session — voice-thread persistence (text transcriptions)."""

import json
from datetime import timedelta

from odoo import api, fields, models, _
from odoo.exceptions import AccessError

from odoo.addons.pns_ai_mcp.utils import record_marks
from odoo.addons.pns_ai_mcp.utils.markup_rename import rename_stored_markup

from ..utils.auth import require_same_user

_MAX_HISTORY = 24
_QUERY_DATA_TTL_HOURS = 24
_LIST_LIMIT = 30
_SHOWN_LABELS = 12
RETENTION_PARAM = 'pns_secretary.session_retention_days'
DEFAULT_RETENTION_DAYS = 30


class SecretarySession(models.Model):
    _name = 'secretary.session'
    _description = 'Secretary Session'
    _order = 'last_used_date desc, id desc'
    _rec_name = 'name'

    name = fields.Char(string='Session name', required=True)
    user_id = fields.Many2one(
        'res.users', string='User',
        ondelete='set null', index=True,
    )
    messages = fields.Text(
        string='Messages',
        help='JSON list of {role, content, timestamp}.',
    )
    last_used_date = fields.Datetime(
        string='Last used', default=fields.Datetime.now, index=True,
    )
    last_query_code = fields.Text(
        string='Last successful data query',
        help='Python of the last successful data query in this walkie '
             'thread. Re-injected on the next turn so follow-ups reuse it. '
             'Not shown to the user.',
    )
    last_query_data = fields.Text(
        string='Last dataset (cache)',
        help='JSON rows of the last successful data query in this walkie '
             'thread. Re-injected as previous_result on the next turn. '
             'Expires by age. Not shown to the user.',
    )
    last_query_data_date = fields.Datetime(
        string='Dataset cache time',
        help='When last_query_data was cached. Used to expire the cache.',
    )
    last_domain_codes = fields.Text(
        string='Last domain packs',
        help='JSON of domain pack codes from the last walkie turn. '
             'The next turn unions them with this sentence. Not shown.',
    )
    marked_refs = fields.Text(
        string='Marked records',
        help='JSON of {model, id, label} the user tapped on the last table. '
             'Narrows the dataset of the next turn and feeds the '
             'transcriber the names it is about to hear.',
    )
    last_record = fields.Text(
        string='Last record written',
        help='JSON {model, id, label} of the last record this thread '
             'created or changed. What «add this» is about when the '
             'sentence does not say. Told to the engine, never a filter.',
    )

    def init(self):
        super().init()
        rename_stored_markup(self.env.cr, self._table, 'messages')

    @api.model
    def _cron_purge_old_sessions(self):
        """Delete threads unused for ``pns_secretary.session_retention_days``.

        Threads whose user was deleted go the same way. 0 = keep forever.
        """
        raw = self.env['ir.config_parameter'].sudo().get_param(
            RETENTION_PARAM, DEFAULT_RETENTION_DAYS,
        )
        try:
            days = int(raw)
        except (TypeError, ValueError):
            days = DEFAULT_RETENTION_DAYS
        if days <= 0:
            return 0
        edge = fields.Datetime.now() - timedelta(days=days)
        old = self.sudo().search([('last_used_date', '<', edge)])
        count = len(old)
        old.unlink()
        return count

    def get_message_list(self):
        self.ensure_one()
        raw = (self.messages or '').strip()
        if not raw:
            return []
        try:
            data = json.loads(raw)
        except (ValueError, TypeError):
            return []
        return data if isinstance(data, list) else []

    def history_for_engine(self):
        """Role/content pairs for AgentEngine. Tables stay on screen, not in the prompt."""
        out = []
        for msg in self.get_message_list():
            role = msg.get('role')
            raw = msg.get('content')
            content = raw.strip() if isinstance(raw, str) else ''
            if role in ('user', 'assistant') and content:
                out.append({'role': role, 'content': content})
        out = out[-_MAX_HISTORY:]
        try:
            from odoo.addons.pns_ai_mcp.utils.history_compact import (
                compact_history_for_llm,
            )
            return compact_history_for_llm(out)
        except Exception:
            return out

    def append_user(self, user_text, replace_last=False):
        """Store the prompt as soon as the job is queued (survives Back).

        A pencil fix of the sentence still in flight replaces that line.
        Left in the thread, the engine answers the words that were wrong.
        """
        self.ensure_one()
        if not isinstance(user_text, str) or not user_text.strip():
            return self.get_message_list()
        now = fields.Datetime.to_string(fields.Datetime.now())
        rows = self.get_message_list()
        row = {
            'role': 'user',
            'content': user_text.strip(),
            'timestamp': now,
        }
        if replace_last and rows and rows[-1].get('role') == 'user':
            rows[-1] = row
        else:
            rows.append(row)
        self._write_own({
            'messages': json.dumps(rows, ensure_ascii=False),
            'last_used_date': fields.Datetime.now(),
        })
        return rows

    def append_assistant(self, assistant_text, speak=None):
        """One walkie line. No fake user turn."""
        self.ensure_one()
        if not isinstance(assistant_text, str) or not assistant_text.strip():
            return self.get_message_list()
        now = fields.Datetime.to_string(fields.Datetime.now())
        rows = self.get_message_list()
        row = {
            'role': 'assistant',
            'content': assistant_text.strip(),
            'timestamp': now,
        }
        if isinstance(speak, str) and speak.strip():
            row['speak'] = speak.strip()
        rows.append(row)
        self._write_own({
            'messages': json.dumps(rows, ensure_ascii=False),
            'last_used_date': fields.Datetime.now(),
        })
        return rows

    def append_table(self, html, key, query=None, table_id=None):
        """A listing, kept in the thread the way a finished card is.

        The table the phone drew lived only on that screen. A reinstall
        reads the thread and nothing else, so the rows were gone and the
        cards were not. The words stay out of the prompt: ``content`` is
        empty and ``speak`` is not set.
        """
        self.ensure_one()
        if not isinstance(html, str) or not html.strip():
            return None
        now = fields.Datetime.to_string(fields.Datetime.now())
        table = {
            'html': html,
            'key': key or '',
        }
        # The filter that drew these rows. The loupe wakes this same list.
        # An AI table has no filter, so it carries none.
        if isinstance(query, dict) and query.get('lines'):
            table['query'] = query
        if table_id:
            table['id'] = table_id
        row = {
            'role': 'assistant',
            'content': '',
            'timestamp': now,
            'table': table,
        }
        rows = self.get_message_list()
        rows.append(row)
        self._write_own({
            'messages': json.dumps(rows, ensure_ascii=False),
            'last_used_date': fields.Datetime.now(),
        })
        return row

    def write_table(self, table_id, html, key, query=None):
        """The same listing, new rows. A missing id is a new table."""
        self.ensure_one()
        tid = (table_id or '').strip()
        if not isinstance(html, str) or not html.strip():
            return tid
        if not tid:
            tid = 't%s' % fields.Datetime.now().strftime('%Y%m%d%H%M%S%f')
            self.append_table(html, key, query, table_id=tid)
            return tid
        rows = self.get_message_list()
        for row in rows:
            table = row.get('table') if isinstance(row.get('table'), dict) else None
            if not table or table.get('id') != tid:
                continue
            table['html'] = html
            table['key'] = key or table.get('key') or ''
            if isinstance(query, dict) and query.get('lines'):
                table['query'] = query
            row['table'] = table
            self._write_own({
                'messages': json.dumps(rows, ensure_ascii=False),
                'last_used_date': fields.Datetime.now(),
            })
            return tid
        self.append_table(html, key, query, table_id=tid)
        return tid

    def append_batch(self, batch_id, kind):
        """The pile and its kind, kept in the thread the way a listing is.

        The card lived only on that screen. A reload reads the thread and
        nothing else, so the pile was gone and the other cards were not.
        The words stay out of the prompt: ``content`` is empty.
        """
        self.ensure_one()
        try:
            bid = int(batch_id)
        except (TypeError, ValueError):
            return None
        if bid <= 0:
            return None
        now = fields.Datetime.to_string(fields.Datetime.now())
        row = {
            'role': 'assistant',
            'content': '',
            'timestamp': now,
            'batch': {'id': bid, 'kind': kind},
        }
        rows = self.get_message_list()
        rows.append(row)
        self._write_own({
            'messages': json.dumps(rows, ensure_ascii=False),
            'last_used_date': fields.Datetime.now(),
        })
        return row

    def _batch_ids_in_thread(self):
        known = set()
        for msg in self.get_message_list():
            if not isinstance(msg, dict):
                continue
            batch = msg.get('batch')
            if not isinstance(batch, dict):
                continue
            try:
                bid = int(batch.get('id') or 0)
            except (TypeError, ValueError):
                continue
            if bid:
                known.add(bid)
        return known

    def adopt_batches(self):
        """Piles opened before the thread kept them, put back in order."""
        self.ensure_one()
        known = self._batch_ids_in_thread()
        found = self.env['secretary.scan.batch'].sudo().search([
            ('session_id', '=', self.id),
            ('user_id', '=', self.user_id.id),
        ], order='id')
        for batch in found:
            if batch.id in known or not batch.line_ids:
                continue
            self.append_batch(batch.id, batch.capture_kind)

    def append_trace(self, text, lines, record=None, title=None):
        """The filled card and the line that closed it, kept in the thread.

        A script lives on the screen until the next look, which reads the
        thread and nothing else. What was dictated, and whether it became
        a record or was dropped, has to be one of those lines or it is gone.
        The reference is the sentence. The link is stored beside it, not
        written out a second time.
        """
        self.ensure_one()
        said = text.strip() if isinstance(text, str) else ''
        if not said:
            return None
        kept = []
        for line in lines or []:
            if not isinstance(line, dict):
                continue
            label = line.get('label')
            value = line.get('value')
            if not isinstance(label, str) or not label.strip():
                continue
            if not isinstance(value, str) or not value.strip():
                continue
            kept.append({'label': label.strip(), 'value': value.strip()})
        now = fields.Datetime.to_string(fields.Datetime.now())
        row = {
            'role': 'assistant',
            'content': said,
            'timestamp': now,
            'speak': said,
            'trace': {'lines': kept},
        }
        heading = title.strip() if isinstance(title, str) else ''
        if heading:
            row['trace']['title'] = heading
        ref = record if isinstance(record, dict) else None
        model = (ref or {}).get('model')
        try:
            rid = int((ref or {}).get('id') or 0)
        except (TypeError, ValueError):
            rid = 0
        if isinstance(model, str) and model.strip() and rid:
            kept_record = {
                'model': model.strip(),
                'id': rid,
                'name': (ref.get('name') or '').strip()
                if isinstance(ref.get('name'), str) else '',
            }
            key = ref.get('key')
            if isinstance(key, str) and key.strip():
                kept_record['key'] = key.strip()
            row['trace']['record'] = kept_record
        rows = self.get_message_list()
        rows.append(row)
        self._write_own({
            'messages': json.dumps(rows, ensure_ascii=False),
            'last_used_date': fields.Datetime.now(),
        })
        return row

    def get_fresh_query_data(self):
        """Cached rows if still inside the TTL; otherwise None."""
        self.ensure_one()
        if not self.last_query_data or not self.last_query_data_date:
            return None
        age = fields.Datetime.now() - self.last_query_data_date
        if age > timedelta(hours=_QUERY_DATA_TTL_HOURS):
            self._write_own({
                'last_query_data': False,
                'last_query_data_date': False,
            })
            return None
        try:
            return json.loads(self.last_query_data)
        except (ValueError, TypeError):
            return None

    def get_marks(self):
        """Records the user tapped on, as ``{model, id, label}``."""
        self.ensure_one()
        try:
            marks = json.loads(self.marked_refs or '[]')
        except (ValueError, TypeError):
            return []
        return marks if isinstance(marks, list) else []

    def remember_marks(self, refs):
        """Keep what the user pointed at. ``None`` leaves the marks alone."""
        self.ensure_one()
        if refs is None:
            return self.get_marks()
        marks = record_marks.clean_marks(refs)
        self._write_own({'marked_refs': json.dumps(marks, ensure_ascii=False) if marks else False})
        return marks

    def forget_marks(self):
        """The tap belonged to the question it went out with. Asked, it is spent.

        Marks that outlive their turn keep narrowing what comes next, and the
        user has no way to see that an answer three sentences later is still
        looking at the rows they pointed at once.
        """
        self.ensure_one()
        if self.marked_refs:
            self._write_own({'marked_refs': False})
        return True

    def marked_labels(self):
        """Names of the marked records, for the transcriber to lean on."""
        self.ensure_one()
        return record_marks.marked_labels(self.get_marks())

    def shown_labels(self, limit=_SHOWN_LABELS):
        """Names of the records the last answer showed, for the transcriber."""
        self.ensure_one()
        rows = self.get_fresh_query_data()
        if not isinstance(rows, list):
            return []
        from odoo.addons.pns_ai_mcp.utils.relaxaicode_render_columns import (
            row_label_for_record,
        )
        out = []
        for row in rows:
            if not isinstance(row, dict) or not row.get('__model'):
                continue
            label = row_label_for_record(row)
            if label and label not in out:
                out.append(label)
            if len(out) >= limit:
                break
        return out

    def marks_sentence(self):
        """The tap, said out loud for the engine. Empty when nothing is marked."""
        self.ensure_one()
        return record_marks.marks_sentence(self.get_marks())

    def remember_record(self, ref):
        """Keep what was just written. It stays until something else is."""
        self.ensure_one()
        marks = record_marks.clean_marks([ref] if isinstance(ref, dict) else [])
        if not marks:
            return {}
        self._write_own({'last_record': json.dumps(marks[0], ensure_ascii=False)})
        return marks[0]

    def get_last_record(self):
        """``{model, id, label}`` of what this thread last wrote."""
        self.ensure_one()
        try:
            ref = json.loads(self.last_record or '{}')
        except (ValueError, TypeError):
            return {}
        return ref if isinstance(ref, dict) else {}

    def last_record_sentence(self):
        """The record just written, for the engine. Empty when there is none."""
        self.ensure_one()
        return record_marks.last_write_sentence(self.get_last_record())

    def narrow_query_data(self, rows):
        """The marked rows of the cached dataset, or all of them."""
        self.ensure_one()
        return record_marks.narrow_rows(self.get_marks(), rows)

    def get_last_domain_payload(self):
        """Ages ``{code: n}`` when stored; otherwise the code list."""
        self.ensure_one()
        try:
            from odoo.addons.pns_ai_mcp.utils.domain_index import (
                parse_domain_ages,
                parse_domain_codes,
            )
            ages = parse_domain_ages(self.last_domain_codes)
            if ages:
                return ages
            return parse_domain_codes(self.last_domain_codes)
        except Exception:
            return []

    def remember_engine_reuse(self, query_code=None, query_data=None,
                              domain_codes=None):
        """Keep the last good dataset / packs. Skip keys that were not emitted."""
        self.ensure_one()
        vals = {}
        if query_code:
            vals['last_query_code'] = query_code
        if query_data is not None:
            vals['last_query_data'] = json.dumps(
                query_data, default=str, ensure_ascii=False,
            )
            vals['last_query_data_date'] = fields.Datetime.now()
        if domain_codes is not None:
            vals['last_domain_codes'] = (
                json.dumps(domain_codes, ensure_ascii=False)
                if domain_codes else False
            )
        if vals:
            self._write_own(vals)
        return True

    @api.model
    def for_user(self, user, session_id):
        """This user's thread, or nothing. Never creates one."""
        require_same_user(self.env, user)
        try:
            rec = self.sudo().browse(int(session_id))
        except (TypeError, ValueError):
            return self.browse()
        if rec.exists() and rec.user_id.id == user.id:
            return rec
        return self.browse()

    @api.model
    def create_fresh(self, user):
        """A new empty thread. The button asked for one, so the last one stays."""
        require_same_user(self.env, user)
        name = _('Walkie %s') % fields.Datetime.to_string(fields.Datetime.now())
        return self.sudo().create({
            'name': name,
            'user_id': user.id,
            'messages': '[]',
        })

    def _require_owner(self):
        """RPC can name this thread. Only its user, or the system, may pass.

        ``sudo()`` skips the record rule, so the check has to happen before it.
        """
        if self.env.su or self.env.user._is_superuser():
            return
        for rec in self:
            if rec.user_id.id != self.env.uid:
                raise AccessError(_(
                    'Only the owner can open this Secretary row.'
                ))

    def _write_own(self, vals):
        """What the thread keeps. Users read their threads and never write them.

        The turn, the list and the marks all land here, on the owner's row only.
        ``sudo()`` skips the record rule, so the owner is checked first.
        """
        self._require_owner()
        return self.sudo().write(vals)

    def note_opened(self):
        """This phone is in this thread, so it stays the current one."""
        self.ensure_one()
        self._require_owner()
        self.sudo().write({'last_used_date': fields.Datetime.now()})
        return True

    def get_or_create_for(self, user, session_id=None):
        """The named thread when it is this user's.

        A named id that is not this user's thread never opens that row.
        It opens a new empty thread, so the phone can keep talking.
        With no id, the latest thread, or a new one if there is none.
        """
        require_same_user(self.env, user)
        if session_id:
            found = self.for_user(user, session_id)
            if found:
                return found
            return self.create_fresh(user)
        latest = self.sudo().search(
            [('user_id', '=', user.id)],
            order='last_used_date desc, id desc',
            limit=1,
        )
        if latest:
            return latest
        return self.create_fresh(user)

    def list_payload(self):
        self.ensure_one()
        return {
            'id': self.id,
            'name': self.name or '',
        }

    @api.model
    def list_for_user(self, user, limit=_LIST_LIMIT):
        require_same_user(self.env, user)
        return self.sudo().search(
            [('user_id', '=', user.id)],
            order='last_used_date desc, id desc',
            limit=limit,
        )

    def delete_owned(self, user):
        self.ensure_one()
        require_same_user(self.env, user)
        if self.user_id.id != user.id:
            return False
        self.sudo().unlink()
        return True

    @api.model
    def delete_all_owned(self, user):
        """Every thread of this user, gone. Returns how many there were.

        One at a time is the safe way to delete the wrong one; a phone
        that has been talked to for a month is a list nobody is going to
        empty row by row.
        """
        require_same_user(self.env, user)
        rows = self.sudo().search([('user_id', '=', user.id)])
        count = len(rows)
        rows.unlink()
        return count
