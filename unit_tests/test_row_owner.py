# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""A dictated card and a photo pile belong to the person who made them."""
import re
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT / 'common'))
_XML = (
    _ROOT / 'common' / 'security' / 'secretary_security.xml'
).read_text(encoding='utf-8')
_DRAFT = (
    _ROOT / 'common' / 'models' / 'secretary_draft.py'
).read_text(encoding='utf-8')
_BATCH = (
    _ROOT / 'common' / 'models' / 'secretary_scan_batch.py'
).read_text(encoding='utf-8')


def _record(xml, xmlid):
    return xml.split('id="%s"' % xmlid, 1)[1].split('</record>', 1)[0]


def test_the_rules_keep_each_user_on_their_own_rows():
    draft = _record(_XML, 'secretary_draft_rule_own')
    batch = _record(_XML, 'secretary_scan_batch_rule_own')
    line = _record(_XML, 'secretary_scan_batch_line_rule_own')
    assert "[('user_id', '=', user.id)]" in draft
    assert "[('user_id', '=', user.id)]" in batch
    assert "[('batch_id.user_id', '=', user.id)]" in line
    assert 'base.group_user' in draft
    assert 'base.group_user' in batch
    assert 'base.group_user' in line
    assert 'group_system' not in draft
    assert 'group_system' not in batch
    assert 'group_system' not in line


def test_the_old_billable_is_read_by_accounting_only():
    acl = (_ROOT / 'common' / 'security' / 'ir.model.access.csv').read_text(
        encoding='utf-8',
    )
    assert ',model_secretary_ticket,base.group_user,' not in acl
    assert 'secretary_ticket_rule' not in _XML


def test_keep_and_add_line_look_at_the_owner_before_sudo():
    keep = _DRAFT.split('def keep(')[1].split('\n    def ')[0]
    assert keep.index('_require_owner') < keep.index('.sudo()')
    add = _BATCH.split('def add_line')[1].split('def pin_later')[0]
    assert add.index('_require_owner') < add.index('.sudo()')
    sweep = _DRAFT.split('def sweep_stale')[1].split('\n    def ')[0]
    assert sweep.index('_is_superuser') < sweep.index('.sudo()')


def test_a_thread_and_the_walkie_prefs_look_at_the_owner_before_sudo():
    session = (_ROOT / 'common' / 'models' / 'secretary_session.py').read_text(
        encoding='utf-8',
    )
    opened = session.split('def note_opened')[1].split('\n    def ')[0]
    assert opened.index('_require_owner') < opened.index('.sudo()')
    users = (_ROOT / 'common' / 'models' / 'res_users.py').read_text(
        encoding='utf-8',
    )
    for name in ('set_secretary_flavour', 'set_secretary_prefs'):
        body = users.split('def %s' % name)[1].split('\n    def ')[0]
        assert body.index('_secretary_require_self') < body.index('.sudo()')


def test_the_kind_refresh_is_not_an_rpc_name():
    kind = (_ROOT / 'common' / 'models' / 'secretary_draft_kind.py').read_text(
        encoding='utf-8',
    )
    assert 'def refresh_from_models' not in kind
    assert 'def _refresh_from_models' in kind


def test_an_ack_the_screen_drops_is_not_painted_raw():
    door = (_ROOT / 'common' / 'controllers' / 'secretary.py').read_text(
        encoding='utf-8',
    )
    assert 'screen_html(ack.strip()) or ack' not in door


def test_a_named_user_is_checked_before_sudo():
    session = (
        _ROOT / 'common' / 'models' / 'secretary_session.py'
    ).read_text(encoding='utf-8')
    draft = _DRAFT
    batch = _BATCH
    job = (
        _ROOT / 'common' / 'models' / 'secretary_turn_job.py'
    ).read_text(encoding='utf-8')
    named = {
        session: (
            'for_user', 'create_fresh', 'get_or_create_for',
            'list_for_user', 'delete_owned', 'delete_all_owned',
        ),
        draft: ('open_for', 'listing_for', 'mine', 'start_for'),
        batch: ('open_for', 'mine'),
        job: ('reclaim_stale', 'live_for_user', 'live_for_session', 'enqueue'),
    }
    for src, names in named.items():
        for name in names:
            body = src.split('def %s' % name)[1].split('\n    def ')[0]
            assert 'require_same_user' in body
            if '.sudo()' in body:
                assert body.index('require_same_user') < body.index('.sudo()')


def test_the_turn_result_is_not_the_owners_to_write():
    job = (
        _ROOT / 'common' / 'models' / 'secretary_turn_job.py'
    ).read_text(encoding='utf-8')
    write = job.split('def write(')[1].split('\n    def ')[0]
    assert '_system_write' in write
    assert "'state'" in job.split('_SYSTEM_WRITES')[1].split(')')[0]
    assert 'The system writes this turn.' in write
    assert 'self.sudo().write' in job.split('def _process')[1].split('def _flush_status')[0]
    assert 'job.sudo().write' in job.split('def _finish_row')[1].split('def _notify_phone')[0]
    made = job.split('def create(')[1].split('\n    def ')[0]
    assert "row['user_id'] = self.env.uid" in made
    assert "row['state'] = 'queued'" in made


def test_the_photo_address_does_not_carry_the_key():
    door = (
        _ROOT / 'common' / 'controllers' / 'secretary.py'
    ).read_text(encoding='utf-8')
    messages = door.split('def _messages_for_phone')[1].split('\ndef ')[0]
    assert 'api_key' not in messages
    line = door.split("'/secretary/batch/<int:batch_id>/line/")[1].split(
        'def batch_line_image',
    )[0]
    assert "methods=['POST']" in line
    assert '_key_in_query()' in door.split('def batch_line_image')[1].split('\n    def ')[0]
    row = _BATCH.split('def phone_row')[1].split('\n    def ')[0]
    assert 'api_key=%s' not in row
    js = (
        _ROOT / 'common' / 'static' / 'src' / 'app' / 'js' / 'app.js'
    ).read_text(encoding='utf-8')
    assert 'function loadDoorPhoto' in js
    assert 'function doorPhotoPath' in js


def test_the_phone_reads_reply_text_in_a_parsed_document():
    js = (_ROOT / 'common' / 'static' / 'src' / 'app' / 'js' / 'app.js').read_text(
        encoding='utf-8',
    )
    plain = js.split('function plainReply')[1].split('\n    function ')[0]
    assert 'DOMParser' in plain
    assert 'innerHTML' not in plain
    assert "'/secretary/sessions?api_key=" not in js


def test_the_owner_reads_the_thread_and_the_door_writes_it():
    """Write right on these rows was a way to hand a thread to someone else."""
    acl = (_ROOT / 'common' / 'security' / 'ir.model.access.csv').read_text(
        encoding='utf-8',
    )
    rows = {}
    for line in acl.splitlines()[1:]:
        bits = line.split(',')
        rows[(bits[2], bits[3])] = bits[4:]
    for model in (
        'secretary_session', 'secretary_turn_job', 'secretary_draft',
        'secretary_scan_batch', 'secretary_scan_batch_line',
    ):
        assert rows[('model_%s' % model, 'base.group_user')] == ['1', '0', '0', '0']
        assert rows[('model_%s' % model, 'base.group_system')] == ['1', '1', '1', '1']


def test_what_a_thread_keeps_is_written_on_the_owners_row_only():
    session = (_ROOT / 'common' / 'models' / 'secretary_session.py').read_text(
        encoding='utf-8',
    )
    assert re.search(r'(?<![\w.])self\.write\(', session) is None
    own = session.split('def _write_own')[1].split('\n    def ')[0]
    assert own.index('_require_owner') < own.index('.sudo().write')
    for name in ('append_assistant', 'append_table', 'write_table', 'remember_marks'):
        body = session.split('def %s(' % name)[1].split('\n    def ')[0]
        assert '_write_own(' in body
    door = (_ROOT / 'common' / 'controllers' / 'secretary.py').read_text(
        encoding='utf-8',
    )
    for found in re.finditer(r'(\S+)\.(write|create)\(\{', door):
        assert found.group(1).endswith('.sudo()')


def test_a_stored_thread_is_cleaned_again_before_the_phone_paints_it():
    """The row is read as whatever it holds now, not as what was written."""
    from utils.screen_html import screen_html, stored_html
    from utils.list_script import table_html

    table = table_html(
        'res.partner', [{'label': 'Name', 'link': True}, {'label': 'City'}],
        [{'id': 7, 'cells': ['ACME & Co', 'Villaejemplo']}],
    )
    assert stored_html(table) == table
    reply = screen_html(
        'Call [Juan](/web#id=5&model=res.partner&view_type=form) on [[date:Day]] '
        '![p](/web/image/res.partner/5/image_128) **now**'
    )
    assert stored_html(reply) == reply
    planted = stored_html(
        '<p onclick="go()">hi</p><img src=x onerror=go()>'
        '<script>go()</script><table><tr data-id="1 or 2"><td>x</td></tr></table>'
    )
    assert 'onclick' not in planted
    assert 'onerror' not in planted
    assert 'script' not in planted
    assert 'data-id' not in planted
    door = (_ROOT / 'common' / 'controllers' / 'secretary.py').read_text(
        encoding='utf-8',
    )
    messages = door.split('def _messages_for_phone')[1].split('\ndef ')[0]
    assert "stored_html(content)" in messages
    assert "stored_html(table.get('html'))" in messages
