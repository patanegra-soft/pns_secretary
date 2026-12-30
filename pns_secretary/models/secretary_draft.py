# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""A record being dictated, kept where the phone cannot lose it.

Dictating a notice takes minutes, out of a pocket, between a call and a
photo. Android freezes the app on every one of those and kills whatever
request was in the air, so a script that lived only on the phone had to be
written down, read back, retried and guarded, and it was still lost the
day the web view was reclaimed with no network to restore it from.

Here it is a row, which is what the turn has always been: there is a
number, and coming back means asking about it. Its own model and not a
half-written notice —nobody finds this in the list of notices— and nothing
of the real record exists until the plan on it is authorised.
"""
import json
import logging

from odoo import _, api, fields, models
from odoo.exceptions import AccessError

from odoo.addons.pns_base.utils.compat import check_access

from ..utils.auth import require_same_user

_logger = logging.getLogger(__name__)

#: Untouched for this long, nobody is coming back to it. A card dictated
#: last month is not a card: it is a row that answers a question nobody is
#: asking, and it keeps a name and an address in it while it waits.
STALE_DAYS = 7


class SecretaryDraft(models.Model):
    _name = 'secretary.draft'
    _description = 'Secretary draft'
    _order = 'last_used_date desc, id desc'

    user_id = fields.Many2one(
        'res.users', required=True, index=True, ondelete='cascade',
    )
    # Gone with the module that published it: a draft of something this
    # instance can no longer create is a card that opens onto nothing.
    kind_id = fields.Many2one(
        'secretary.draft.kind', required=True, ondelete='cascade',
    )
    #: The record being changed, or zero for one being born.
    record_id = fields.Integer(default=0)
    #: A filter, not a record. Same row so the shell can watch it land,
    #: but not the add card of this kind: opening one must not resume the
    #: other.
    is_listing = fields.Boolean(default=False, index=True)
    values_json = fields.Text()
    labels_json = fields.Text()
    #: The lists still to pick from. Part of the state and not of the last
    #: answer: coming back to a card that was asking which customer, and
    #: finding it asking nothing, reads as the question having been settled.
    choices_json = fields.Text()
    #: What the AI proposed on this card, by field: the value while nobody
    #: has touched it, false once a person has. An emptied one stays empty.
    proposed_json = fields.Text()
    #: Whether anything has been said to it yet. On a record that already
    #: exists this is what closes the card —there is nothing owed to begin
    #: with— and it cannot be read off the values, which start out holding
    #: everything the record already says.
    touched = fields.Boolean(default=False)
    #: The plan waiting to be authorised, by its code (CREA…, WRIT…).
    #: Text: that code is a prefix plus digits. Stored as an integer, the
    #: plan was created and the card then showed the conversion error.
    verification_id = fields.Char()
    last_used_date = fields.Datetime(
        index=True, default=fields.Datetime.now,
    )

    def _as_dict(self, raw):
        try:
            data = json.loads(raw or '{}')
        except ValueError:
            return {}
        return data if isinstance(data, dict) else {}

    def _as_list(self, raw):
        try:
            data = json.loads(raw or '[]')
        except ValueError:
            return []
        return data if isinstance(data, list) else []

    def values(self):
        self.ensure_one()
        return self._as_dict(self.values_json)

    def labels(self):
        self.ensure_one()
        return self._as_dict(self.labels_json)

    def choices(self):
        self.ensure_one()
        return self._as_list(self.choices_json)

    def proposed(self):
        self.ensure_one()
        return self._as_dict(self.proposed_json)

    @api.model
    def open_for(self, user):
        """The add or edit being dictated, or nothing.

        A listing is another card: it stays on the thread when this one
        opens, the way the table it drew already does.
        """
        require_same_user(self.env, user)
        return self.sudo().search([
            ('user_id', '=', user.id),
            ('is_listing', '=', False),
        ], limit=1)

    @api.model
    def listing_for(self, user):
        """The filter card. One, and it outlives opening an add."""
        require_same_user(self.env, user)
        return self.sudo().search([
            ('user_id', '=', user.id),
            ('is_listing', '=', True),
        ], limit=1)

    @api.model
    def mine(self, user, draft_id):
        """This user's draft by number, or nothing. Never somebody else's."""
        require_same_user(self.env, user)
        try:
            rec = self.sudo().browse(int(draft_id))
        except (TypeError, ValueError):
            return self.browse()
        if rec.exists() and rec.user_id.id == user.id:
            return rec
        return self.browse()

    @api.model
    def start_for(self, user, kind, record_id=0, listing=False, fresh=False):
        """Open the card for this kind, on this record or on a new one.

        The same one comes back when it is the same thing being dictated,
        so coming back to the app is carrying on and not starting over.
        Choosing it again from the button is not that: ``fresh`` throws
        the old filter away. A list is another card of the same kind: it
        must not resume the add that was open, and the add must not
        resume the list.
        """
        require_same_user(self.env, user)
        rid = 0 if listing else int(record_id or 0)
        same = self.sudo().search([
            ('user_id', '=', user.id),
            ('kind_id', '=', kind.id),
            ('record_id', '=', rid),
            ('is_listing', '=', bool(listing)),
        ], limit=1)
        if same and not fresh:
            same.touch()
            return same
        family = self.sudo().search([
            ('user_id', '=', user.id),
            ('is_listing', '=', bool(listing)),
        ])
        family.unlink()
        return self.sudo().create({
            'user_id': user.id,
            'kind_id': kind.id,
            'record_id': rid,
            'is_listing': bool(listing),
        })

    def init(self):
        super().init()
        self._verification_code_is_text()

    def _verification_code_is_text(self):
        """The column was an integer. The code it stores is not.

        ``-u`` does not retype a column on its own. Left as an integer,
        writing CREA00000054 is the error that landed on the card.
        """
        cr = self.env.cr
        cr.execute("""
            SELECT data_type FROM information_schema.columns
            WHERE table_name = 'secretary_draft'
              AND column_name = 'verification_id'
        """)
        row = cr.fetchone()
        if not row or row[0] in ('character varying', 'text'):
            return
        cr.execute("""
            ALTER TABLE secretary_draft
            ALTER COLUMN verification_id TYPE varchar
            USING CASE
                WHEN verification_id IS NULL OR verification_id = 0 THEN NULL
                ELSE verification_id::varchar
            END
        """)

    def _require_owner(self):
        """RPC can name this row. Only its user, or the system, may pass.

        The HTTP door already holds a sudo recordset after it has checked
        the user. ``sudo()`` skips the record rule, so the check has to
        happen before it.
        """
        if self.env.su or self.env.user._is_superuser():
            return
        for rec in self:
            if rec.user_id.id != self.env.uid:
                raise AccessError(_(
                    'Only the owner can open this Secretary row.'
                ))

    def touch(self):
        self.ensure_one()
        self._require_owner()
        self.sudo().write({'last_used_date': fields.Datetime.now()})
        return True

    def keep(self, values=None, labels=None, choices=None,
             verification_id=None, touched=None, proposed=None):
        """Write down where the dictation stands. The only writer there is."""
        self.ensure_one()
        self._require_owner()
        vals = {'last_used_date': fields.Datetime.now()}
        if values is not None:
            vals['values_json'] = json.dumps(values or {})
        if labels is not None:
            vals['labels_json'] = json.dumps(labels or {})
        if choices is not None:
            vals['choices_json'] = json.dumps(choices or [])
        if proposed is not None:
            vals['proposed_json'] = json.dumps(proposed or {})
        if verification_id is not None:
            code = verification_id
            if code in (0, '0', False, None, ''):
                code = False
            else:
                code = str(code)
            vals['verification_id'] = code
        if touched is not None:
            vals['touched'] = bool(touched)
        self.sudo().write(vals)
        return True

    def proposal(self):
        """The write this card would authorise, or why it cannot.

        ``steps`` when there is something to confirm. ``missing`` when a
        required line is empty. ``unchanged`` when an existing record
        already says this.
        """
        self.ensure_one()
        state = self.payload()
        if not state:
            return {'error': 'unknown_kind'}
        kind = self.kind_id
        from ..utils.draft_script import (
            as_steps, changed, emptied_required, still_missing,
        )

        values = state['values']
        record = None
        if self.record_id:
            record = self.env[kind.model_name].browse(self.record_id)
        script = state['script']
        if record is None:
            missing = still_missing(script, values)
            if missing:
                return {'missing': missing}
            written = values
        else:
            written = changed(script, values)
            missing = emptied_required(script, values)
            if missing:
                return {'missing': missing}
            if not written:
                return {'error': 'unchanged'}
        return {
            'steps': as_steps(
                self.env, kind, written,
                record_id=record.id if record is not None else None,
            ),
            'title': kind.name,
        }

    def plan_missing(self, script, values):
        """Lines that make this card not a write, from the values in hand.

        Does not read the row back. The say request uses it before it
        locks the draft.
        """
        self.ensure_one()
        from ..utils.draft_script import emptied_required, still_missing

        if self.record_id:
            return emptied_required(script, values)
        return still_missing(script, values)

    def delete_pending_row(self, code):
        """Drop a pending authorisation without telling the listeners.

        Its own cursor, committed before this request locks the draft.
        Confirm takes the plan first and the draft second. Doing it the
        other way round in the same transaction is how the two wait on
        each other. A busy row is left for the next look: this call does
        not wait. No bus message: toast, status and the phone just stop
        seeing the row.
        """
        self.ensure_one()
        code = (code or '').strip()
        if not code:
            return False
        from odoo import SUPERUSER_ID, api

        registry = self.env.registry
        uid = self.env.uid
        try:
            with registry.cursor() as cr:
                cr.execute("SET LOCAL lock_timeout = '200ms'")
                env = api.Environment(cr, SUPERUSER_ID, {})
                table = env['ai.safe.operation']._table
                cr.execute(
                    """
                    DELETE FROM %s
                     WHERE verification_id = %%s
                       AND user_id = %%s
                       AND status = 'pending'
                       AND COALESCE(executed, false) = false
                    """ % table,
                    (code, uid),
                )
                cr.commit()
        except Exception:
            _logger.warning(
                'Secretary: pending plan %s was busy; left for the next look',
                code, exc_info=True,
            )
            return False
        return True

    def discard_pending_plan(self):
        """The card is no longer a write. Drop the proposal, do not cancel it.

        A cancelled row is a decision the person made. This one was only
        the previous shape of the card.
        """
        self.ensure_one()
        code = (self.verification_id or '').strip()
        if code and not self.delete_pending_row(code):
            return False
        self.keep(verification_id=False)
        return True

    def rewrite_pending(self, script, values):
        """New steps on the pending authorisation, before the draft is locked."""
        self.ensure_one()
        code = (self.verification_id or '').strip()
        if not code:
            return False
        from ..utils.draft_script import as_steps, changed
        from odoo.addons.pns_ai_mcp.controllers.safe_plan import request_safe_plan

        if self.record_id:
            written = changed(script, values)
            if not written:
                return True
            record_id = self.record_id
        else:
            written = values
            record_id = None
        result = request_safe_plan(
            self.env,
            as_steps(
                self.env, self.kind_id, written, record_id=record_id,
            ),
            title=self.kind_id.name or '',
            tool_name='secretary_draft',
            replace_verification_id=code,
        )
        return bool((result or {}).get('success'))

    def clear_field(self, name):
        """Drop one filter or one dictated value. Speech only ever replaces."""
        self.ensure_one()
        name = (name or '').strip()
        if not name:
            return {}
        values = dict(self.values())
        labels = dict(self.labels())
        values.pop(name, None)
        labels.pop(name, None)
        # Same order as a sentence: the plan, committed, then the draft.
        code = (self.verification_id or '').strip()
        drop = False
        if code and not self.is_listing:
            from ..utils.draft_script import script_for

            record = None
            if self.record_id:
                record = self.env[self.kind_id.model_name].browse(self.record_id)
            script = script_for(self.env, self.kind_id, record=record)
            drop = bool(self.plan_missing(script, values))
            if drop:
                self.delete_pending_row(code)
            else:
                # Still a write. Touch the plan before the draft row, or a
                # confirm that already holds the plan waits on this draft
                # while this request waits on the plan.
                self.rewrite_pending(script, values)
        self.keep(
            values=values, labels=labels, choices=[], touched=True,
            verification_id=False if drop else None,
            # Emptied by hand: nobody proposes it again on this card.
            proposed=dict(self.proposed(), **{name: False}),
        )
        if self.is_listing:
            return self._listing_payload()
        return self.payload()

    def payload(self):
        """Everything the card needs to paint itself, from here.

        Asked for on every look at the app, so a phone that was switched
        away mid-sentence comes back to what the sentence did rather than
        to what it had before saying it.
        """
        self.ensure_one()
        from ..utils.draft_script import script_for, still_missing
        from ..utils.proposals import still_proposed

        kind = self.kind_id
        if not kind or not kind.is_usable():
            return {}
        if self.is_listing:
            return self._listing_payload()
        record = None
        if self.record_id:
            found = self.env[kind.model_name].browse(self.record_id)
            # Rights are asked again on every look, not once when the card
            # was opened: a card full of somebody else's data outlives the
            # day they took that right away.
            try:
                check_access(found, 'write')
                if not found.exists():
                    return {}
            except Exception:
                return {}
            record = found
        # What it already says, once, before anybody talks. A blank card
        # would ask for the customer and the day all over again. A sentence
        # already placed is left alone: coming back must not wipe it.
        if record is not None and not self.touched and not self.values():
            standing = script_for(self.env, kind, record=record)
            got = standing.get('values') or {}
            said = standing.get('labels') or {}
            if got or said:
                self.keep(values=got, labels=said)
        # A blank one starts on whatever its script says it starts on. The
        # salesperson is nearly always whoever is dictating, and a field
        # already filled is one nobody has to say out loud.
        if record is None and not self.touched and not self.values():
            opening = script_for(self.env, kind)
            got = opening.get('values') or {}
            said = opening.get('labels') or {}
            if got or said:
                self.keep(values=got, labels=said)
        values = self.values()
        script = script_for(self.env, kind, record=record, on_card=values)
        missing = still_missing(script, values)
        choices = self.choices()
        return {
            'draft_id': self.id,
            'key': kind.key,
            'script': script,
            'values': values,
            'labels': self.labels(),
            'proposed': still_proposed(self.proposed(), values),
            'choices': choices,
            'missing': missing,
            'owed': self._owed_labels(script, missing, choices),
            # What the card is waiting on is a sentence being placed
            # somewhere else, and from the outside the two look the same.
            # This moves when it lands, which is what tells them apart.
            'at': self.last_used_date and str(self.last_used_date) or '',
            'record': script.get('record') or None,
            'touched': self.touched,
            'verification_id': self.verification_id or '',
            'waiting': bool(self.verification_id),
            'listing': False,
            # One sentence for the pocket. Empty while nobody has to look.
            'note': self._attention_note(script, missing, choices),
        }

    def _listing_payload(self):
        """The filter, as the phone already consumes a list.

        Same keys as an add so the shell can watch it land. ``waiting``
        is the Accept, not an authorisation: nothing is written.
        """
        from odoo.tools.misc import format_date

        from ..utils.list_script import (
            FROM, TO, PICKING, shown_fields, with_pick_lists, defaults, is_ready,
        )

        kind = self.kind_id
        spec = kind.listing()
        if not spec:
            return {}
        values = self.values()
        labels = self.labels()
        # Nothing left is the opening window again. One field cleared
        # stays cleared: only the empty card has no search of its own.
        if not values:
            user = self.user_id
            try:
                today = fields.Date.context_today(user)
            except Exception:
                from datetime import date
                today = date.today()
            name = ''
            try:
                name = user.display_name or user.name or ''
            except Exception:
                name = ''
            values, labels = defaults(user.id, name, today, spec.get('who'))
            self.keep(values=values, labels=labels)
            values = self.values()
            labels = self.labels()
        shown = dict(labels)
        for name in (FROM, TO):
            raw = values.get(name)
            if not raw:
                continue
            try:
                shown[name] = format_date(self.env, raw)
            except Exception:
                shown[name] = raw
        who = spec.get('who') or ''
        field = self.env[kind.model_name]._fields.get(who) if who else None
        relation = getattr(field, 'comodel_name', None) or ''
        script = {
            'label': kind.name,
            'fields': with_pick_lists(
                self.env, kind.model_name,
                shown_fields(
                    spec, values, shown, relation, spec.get('who_also'),
                ),
            ),
            'heads': {},
        }
        choices = self.choices()
        return {
            'draft_id': self.id,
            'key': kind.key,
            'listing': True,
            'ask': spec.get('ask') or '',
            'script': script,
            'values': values,
            'labels': shown,
            'choices': choices,
            'missing': [],
            'owed': self._owed_labels(script, [], choices),
            'at': self.last_used_date and str(self.last_used_date) or '',
            'record': None,
            'touched': self.touched,
            'verification_id': '',
            'waiting': is_ready(spec, values, choices),
            'picking': bool(values.get(PICKING)),
            'note': self._attention_note(
                script, [], choices, listing=True,
                ready=is_ready(spec, values, choices),
                ask=spec.get('ask') or '',
            ),
        }

    def filled_lines(self):
        """What was said, in the order the card shows it.

        Empty fields are not part of the trace: a line with nothing on it
        is the script asking, not the record of what happened.
        """
        self.ensure_one()
        from ..utils.draft_script import script_for

        kind = self.kind_id
        if not kind or not kind.is_usable():
            return []
        record = None
        if self.record_id:
            found = self.env[kind.model_name].browse(self.record_id)
            if found.exists():
                record = found
        script = script_for(self.env, kind, record=record)
        labels = self.labels()
        out = []
        for field in script.get('fields') or []:
            name = field.get('name')
            raw = labels.get(name)
            value = raw.strip() if isinstance(raw, str) else ''
            label = (field.get('label') or name or '').strip()
            if not value or not label:
                continue
            out.append({'label': label, 'value': value})
        return out

    def _attention_note(self, script, missing, choices, listing=False,
                        ready=False, ask=''):
        """The one line for a phone that is not looking.

        What the user has to do next, in the labels already on the card.
        A filter that was only opened says nothing: the days are already
        filled and the card is the wait. A sentence that landed does not:
        a select that still has to be narrowed, a list to pick from, or
        the filter ready to accept.
        """
        if self.verification_id:
            return _("Card complete: modify or validate.")
        if any(choice.get('more') for choice in (choices or [])):
            return _(
                'There are more. Say another word to narrow it down.',
            )
        label = ''
        if choices:
            one = choices[0] or {}
            label = (one.get('label') or '').strip()
            if not label:
                named = {
                    field['name']: field['label']
                    for field in (script.get('fields') or [])
                }
                label = named.get(one.get('field')) or ''
            if label:
                return _("Choose: %s") % label
            return _("Choose one")
        if listing:
            if not self.touched:
                return ''
            if ready:
                return _("Ready. The list is waiting.")
            return ask or _("Some fields are still needed to finish.")
        owed = []
        named = {
            field['name']: field['label']
            for field in (script.get('fields') or [])
        }
        for name in missing:
            one = named.get(name)
            if one and one not in owed:
                owed.append(one)
        if len(owed) == 1:
            return _("Still to say: %s") % owed[0]
        if owed:
            return _("Some fields are still needed to finish.")
        return ''

    def _owed_labels(self, script, missing, choices):
        """What is still owed, in the words on the screen.

        Field names are for the code; «date_deadline» in a notification is
        a notification nobody reads. The labels are here —the model's own,
        already in the reader's language— and nowhere else.
        """
        named = {
            field['name']: field['label']
            for field in (script.get('fields') or [])
        }
        out = []
        for name in missing:
            label = named.get(name)
            if label and label not in out:
                out.append(label)
        for choice in choices:
            label = choice.get('label') or named.get(choice.get('field'))
            if label and label not in out:
                out.append(label)
        return out

    @api.model
    def sweep_stale(self, days=STALE_DAYS):
        """Rows nobody is coming back to. Run by the scheduler."""
        if not (self.env.su or self.env.user._is_superuser()):
            raise AccessError(_(
                'Only the system can drop abandoned Secretary drafts.'
            ))
        edge = fields.Datetime.subtract(fields.Datetime.now(), days=days)
        old = self.sudo().search([('last_used_date', '<', edge)])
        count = len(old)
        old.unlink()
        return count
