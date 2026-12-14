# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]

_CONTROLLER = _ROOT / 'common' / 'controllers' / 'secretary.py'
_APP_JS = _ROOT / 'common' / 'static' / 'src' / 'app' / 'js' / 'app.js'
_SW = _ROOT / 'common' / 'static' / 'src' / 'app' / 'sw.js'

_ROUTES = (
    '/secretary/verification/confirm',
    '/secretary/verification/cancel',
    '/secretary/verification/pending',
)


def test_door_routes_take_the_carnet_not_a_cookie():
    src = _CONTROLLER.read_text(encoding='utf-8')
    for route in _ROUTES:
        assert route in src
    assert '/secretary/verification/execute' not in src
    # No cookie route: the phone accepts with its accreditation, not a session.
    assert "auth='user'" not in src
    assert '/secretary/verification/approve' not in src
    assert 'env_for_api_key' in src
    assert 'payload=payload' in src


def test_only_the_owner_resolves_a_plan():
    src = _CONTROLLER.read_text(encoding='utf-8')
    assert 'verification.user_id.id != env.uid' in src
    # The phone door has no admin escalation, unlike the backend one.
    assert 'group_ai_admin' not in src
    owned = src.split('def _owned')[1].split('def _resolve')[0]
    assert 'with_context' in owned
    assert "ctx['lang']" in owned
    assert 'browse(verification.id)' not in owned
    assert 'sudo().search' in owned
    # The engine confirms, with the accreditation: the door never does it itself.
    assert '_resolve_confirm_and_execute(' not in src
    assert src.count('grant._accept(verification)') == 1
    assert 'def resolve_confirm_and_execute' not in src
    assert 'resolve_execute' not in src
    assert 'cancel_by_user' in src
    assert '_confirm_token_ok' not in src
    assert "row['confirm_token']" not in src


def test_card_comes_from_the_engine_event():
    src = _CONTROLLER.read_text(encoding='utf-8')
    assert "ev == 'verification'" in src
    assert "'pending': cards" in src
    assert '_event_text' in src
    assert 'isinstance(content, str)' in src
    assert "acc += evt['content']" not in src


def test_pwa_inbox_lists_pending_without_inventing_copy():
    js = _APP_JS.read_text(encoding='utf-8')
    html = (
        _ROOT / 'common' / 'static' / 'src' / 'app' / 'index.html'
    ).read_text(encoding='utf-8')
    assert '/secretary/verification/approve' not in js
    assert '/secretary/verification/confirm' in js
    assert '/secretary/verification/cancel' in js
    assert '/secretary/verification/pending' in js
    assert 'confirm_token' not in js
    assert 'function showInbox' in js
    assert 'function loadPending' in js
    assert 'showVerification' not in js
    assert "showFloat(box, 'inbox')" in js
    assert 'setPendingCards' in js
    load = js.split('async function loadPending')[1].split('function setDrawer')[0]
    assert 'setPendingCards' in load
    assert 'showInbox()' not in load
    assert "postJson('/secretary/verification/pending'" in load
    merge = js.split('function mergePendingCards')[1].split(
        'function inboxChecked',
    )[0]
    assert 'showInbox()' in merge
    apply = js.split('function applyTurnResult')[1].split(
        'async function attachTurn',
    )[0]
    assert 'loadPending()' in apply
    session = js.split('async function loadSession')[1].split(
        'async function clearChat',
    )[0]
    assert 'setPendingCards(data.pending || [])' in session
    ctrl = (
        _ROOT / 'common' / 'controllers' / 'secretary.py'
    ).read_text(encoding='utf-8')
    sess = ctrl.split('def session_get')[1].split('def sessions_list')[0]
    assert "payload['pending'] = _pending_for_phone(env)" in sess
    pend = ctrl.split('def pending')[1].split('def confirm')[0]
    assert "methods=['GET', 'POST']" in ctrl.split(
        "'/secretary/verification/pending'",
    )[1].split('def pending')[0]
    assert 'payload=payload' in pend
    assert "|| 'Operation'" not in js
    assert '|| "Operation"' not in js
    assert 'id="btn-inbox"' in html
    assert 'id="btn-inbox"' in html.split('<header class="top">')[1].split('</header>')[0]
    assert 'menu-chip' in html
    assert 'hidden' not in html.split('id="btn-inbox"')[1].split('>')[0]
    paint = js.split('function paintInbox')[1].split('function rememberCard')[0]
    assert 'els.inbox.hidden' not in paint
    assert 'els.inboxCount.hidden' in paint
    empty = js.split('function showInbox')[1].split('function loadPending')[0]
    assert 'pending_empty' in empty
    assert 'id="float-layer"' in html
    assert 'id="verifications"' not in html
    thread = html.split('id="thread"')[1].split('</main>')[0]
    assert 'id="float-layer"' not in thread
    assert 'Share' not in html


def test_confirm_says_what_happened_not_how_many_cards():
    """A count told the user nothing: a write that failed read as a done one."""
    js = _APP_JS.read_text(encoding='utf-8')
    ctrl = _CONTROLLER.read_text(encoding='utf-8')
    sess = (
        _ROOT / 'common' / 'models' / 'secretary_session.py'
    ).read_text(encoding='utf-8')
    assert 'function showOutcome' in js
    assert 'res.user_ack_message' in js
    assert 'res.error' in js
    assert 'function recordChips' in js
    assert "t('open_record', 'Open in Odoo')" in js
    assert 'append_assistant' in sess
    assert 'append_assistant' in ctrl
    assert 'user_ack_message' in ctrl
    assert 'attach_verification_chat_hints' in ctrl
    assert "'accepted_n'" in js
    assert "'Accepted: %s'" in js
    assert "'cancelled_n'" in js
    assert "'Cancelled: %s'" in js
    assert "|| \"Operation completed\"" not in js
    # The door speaks the outcome. A silent confirm that only counted cards
    # is gone; quiet on a turn (no bubble) is a different path.
    outcome = js.split('function showOutcome')[1].split('\n    function ')[0]
    assert 'quiet' not in outcome
    assert 'user_ack_message' in outcome


def test_the_card_of_what_was_written_reaches_the_phone_painted():
    """Markdown in a plain bubble reads as punctuation; the screen paints it."""
    js = _APP_JS.read_text(encoding='utf-8')
    ctrl = _CONTROLLER.read_text(encoding='utf-8')
    assert 'from ..utils.screen_html import screen_html' in ctrl
    assert "out['ack_html'] = painted" in ctrl
    assert 'rec.append_assistant(painted' in ctrl
    assert 'res.ack_html' in js
    assert "addBubble('assistant', card, true)" in js


def test_service_worker_keeps_the_door_live_and_drops_the_old_shell():
    sw = _SW.read_text(encoding='utf-8')
    assert "path.indexOf('/secretary/verification/') === 0" in sw
    assert "secretary-shell-v1'" not in sw
    assert "path === '/secretary'" in sw


def test_pwa_hard_reset_is_the_fsm_update_button():
    html = (
        _ROOT / 'common' / 'static' / 'src' / 'app' / 'index.html'
    ).read_text(encoding='utf-8')
    js = _APP_JS.read_text(encoding='utf-8')
    assert 'id="btn-hard-reset"' in html
    assert 'caches.delete' in js
    assert 'unregister()' not in js
    assert "sessionStorage.setItem('secretary_app_update'" in js
    assert 'secretary_api_key' in js
    assert "Update the app?" in js


def test_engine_call_stamps_the_secretary_door():
    src = _CONTROLLER.read_text(encoding='utf-8')
    assert '_make_engine' in src
    assert '_engine_env' in src
    assert "mcp_source_channel" in src
    assert 'source_channel=SECRETARY_DOOR' in src
    assert "source_channel='internal'" not in src
    assert 'agent_code=SECRETARY_AGENT_CODE' in src
    assert '_agent_log_label' not in src
    assert 'mcp_client_label' not in src
    assert 'SECRETARY_AGENT_CODE' in src
    assert "consumer_key='secretary'" in src or "'consumer_key': 'secretary'" in src
    assert '_provider_id_for_turn' in src
    assert 'provider_id=' in src
    assert "sudo().search" in src
    assert "prefix=_TURN_PREFIX" in src
    assert "start_new_turn" in src
    assert 'turn=turn' in src
    assert "_TURN_PREFIX = 'S'" in src
    assert 'def _stamp_request_identity' in src
    assert 'request.mcp_source_channel = SECRETARY_DOOR' in src
    assert 'request.mcp_agent_code = SECRETARY_AGENT_CODE' in src
    assert 'request.mcp_turn_prefix = _TURN_PREFIX' in src
    assert '_bind_turn(env)' in src


def test_door_writes_ai_log_without_the_secret():
    src = _CONTROLLER.read_text(encoding='utf-8')
    door = src.split('def _log_door')[1].split('def _door_reject')[0]
    assert 'create_log_entry' not in door
    assert 'log_row' in door
    assert '_make_engine' in door
    assert '_mcp_log' in door
    assert 'agent_code=SECRETARY_AGENT_CODE' in src
    assert 'Door rejected' in src
    assert 'Turn queued' in src
    assert 'Session opened' in src
    assert 'get_data(as_text=True)' in src
    assert src.index('get_data(as_text=True)') < src.index('jsonrequest')
    assert 'user_prompt=raw' not in src
    assert 'user_prompt=payload' not in src
    assert 'user_prompt=extract_api_key' not in src


def test_webapk_install_uses_secretary_scope():
    ctrl = _CONTROLLER.read_text(encoding='utf-8')
    assert "methods=['GET', 'POST']" in ctrl
    assert "'start_url': '/secretary/'" in ctrl
    assert "'scope': '/secretary/'" in ctrl
    assert "'id': '/secretary/'" in ctrl
    assert "redirect('/secretary/'" in ctrl
    assert "wz_redirect" not in ctrl
    html = (
        _ROOT / 'common' / 'static' / 'src' / 'app' / 'index.html'
    ).read_text(encoding='utf-8')
    assert "register('/secretary/sw.js?v={{pwa_ver}}'" in html
    assert '__secretaryInstall' in html
    js = _APP_JS.read_text(encoding='utf-8')
    assert 'promptInstall' in js
    assert 'els.manifest' not in js



def _fn(src, name):
    return src.split('def %s(' % name)[1].split('\ndef ')[0].split('\n    def ')[0]


def _route(src, path):
    """The decorator of a route, up to its def."""
    return src.split("'%s'" % path)[1].split('def ')[0]


def test_accept_is_the_accreditation_of_the_owner():
    """The phone's own secret, of the key's user, accredited: then the engine accepts."""
    ctrl = _CONTROLLER.read_text(encoding='utf-8')
    secret = _fn(ctrl, '_grant_secret')
    assert "headers.get('X-Grant')" in secret
    assert 'extract_api_key' not in secret
    usable = _fn(ctrl, '_accredited')
    assert "_by_secret(_grant_secret(payload), env.user)" in usable
    assert 'grant._usable()' in usable
    confirm = ctrl.split('def _do_confirm(')[1].split('\n    @http.route')[0]
    assert confirm.index('_accredited(env, payload)') < confirm.index('grant._accept(verification)')
    assert "'error': 'not_accredited'" in confirm
    assert "'accreditation': _accreditation(env, payload)" in confirm
    owned = ctrl.split('def _owned(')[1].split('\n    def ')[0]
    assert 'verification.user_id.id != env.uid' in owned


def test_a_phone_asks_once_and_a_pin_only_hands_the_key():
    ctrl = _CONTROLLER.read_text(encoding='utf-8')
    asks = _fn(ctrl, '_accreditation')
    assert "grant.state != 'revoked'" in asks
    assert 'env.user, _phone_label(_phone_facts(payload)), open_door=not grant,' in asks
    assert 'grant._admit_while_open()._holder_payload()' in asks
    assert '._admit_while_open()' in _fn(ctrl, '_accredited')
    assert "out['secret'] = raw" in asks
    pin = _fn(ctrl, '_hand_key_pin')
    assert "_json({'status': 'pin', 'api_key': result['api_key']})" in pin
    assert '_enroll' not in pin
    sess = ctrl.split('def session_get')[1].split('def sessions_list')[0]
    assert '_accreditation(env, payload) if is_post else None' in sess
    assert "payload['accreditation'] = accreditation" in sess
    assert "'/secretary/accreditation'" in ctrl


def test_the_odoo_button_needs_the_accreditation():
    """Handing the batch over writes in Odoo; the photos wait until then."""
    ctrl = _CONTROLLER.read_text(encoding='utf-8')
    deliver = ctrl.split('def batch_deliver')[1].split('\n    @http.route')[0]
    assert deliver.index('_accredited(env, payload)') < deliver.index('_capture_deliver(')
    assert "'error': 'not_accredited'" in deliver


def test_reading_needs_only_the_key():
    """The accreditation is for approving. The key reads, like Claude or Cursor."""
    ctrl = _CONTROLLER.read_text(encoding='utf-8')
    for name in ('def turn(self', 'def list_run(self', 'def calendar(self'):
        body = ctrl.split(name)[1].split('\n    @http.route')[0]
        assert '_accredited(' not in body, name
        assert 'not_accredited' not in body, name


def test_the_walkie_key_approves_nothing():
    """Neither the AI's plans nor the phone's own scripts, without the accreditation."""
    ctrl = _CONTROLLER.read_text(encoding='utf-8')
    confirm = ctrl.split('def _do_confirm(')[1].split('\n    @http.route')[0]
    assert '_resolve_confirm_and_execute' not in confirm
    assert '_draft_for_plan' not in confirm
    assert 'confirm_token' not in confirm
    card = _fn(ctrl, '_phone_card')
    assert "row.pop('confirm_token', None)" in card
    assert "row['confirm_token']" not in card
    assert 'card_payload(' not in card
    listed = _fn(ctrl, '_pending_for_phone')
    assert 'pending_card_payloads(mint_token=False)' in listed
    assert "pending_card_payloads()" not in ctrl
    turn = _fn(ctrl, '_iter_turn')
    assert 'cards.append(_phone_card(env, {' in turn
    assert "evt.get('confirm_token')" not in turn
    url = _fn(ctrl, '_approval_url')
    assert "pns_ai_mcp.action_ai_safe_operation" in url
    assert "('user_id', '=', env.uid)" in url


def test_accept_carries_the_accreditation_and_shows_the_padlock():
    js = _APP_JS.read_text(encoding='utf-8')
    assert "const GRANT = 'secretary_grant';" in js
    head = js.split('function headers()')[1].split('function errorText')[0]
    assert "h['X-Grant'] = grant" in head
    take = js.split('function takeAccreditation')[1].split('\n    function ')[0]
    assert 'localStorage.setItem(GRANT, String(info.secret))' in take
    assert 'paintLocks()' in take
    locked = js.split('function phoneLocked')[1].split('\n    }')[0]
    assert "accreditation.state !== 'accredited'" in locked
    assert 'postSession' not in js
    assert 'askOdooLogin' not in js
    resolve = js.split('async function resolveMarked')[1].split('\n    async function ')[0]
    assert "'/secretary/verification/confirm'" in resolve
    assert "'/secretary/verification/cancel'" in resolve
    assert 'card.script' not in resolve
    assert resolve.index('phoneLocked()') < resolve.index("'/secretary/verification/confirm'")
    assert resolve.index("res.error === 'not_accredited'") < resolve.index('noteWritten(res)')
    send = js.split('async function sendBatch')[1].split('\n    function ')[0]
    assert "data.error === 'not_accredited'" in send
    session = js.split('async function loadSession')[1].split(
        'async function clearChat',
    )[0]
    assert session.count('takeAccreditation(data.accreditation)') == 1
    back = js.split("on(document, 'visibilitychange'")[1].split('\n    });')[0]
    assert 'if (phoneLocked()) refreshAccreditation();' in back
    inbox = js.split('function showInbox')[1].split('async function loadPending')[0]
    assert 'actions.appendChild(accept);' in inbox
    assert 'pendingCards.some(' not in inbox
    link = js.split('function approvalLink')[1].split('\n    function ')[0]
    assert 'card.script' in link
    assert 'card.odoo_url' in link


def test_the_tray_refreshes_when_the_app_comes_back():
    """Approved in Odoo meanwhile: the card leaves the tray."""
    js = _APP_JS.read_text(encoding='utf-8')
    back = js.split("on(document, 'visibilitychange'")[1].split('\n    });')[0]
    hidden = back.index('return;')
    assert back.index('loadPending()') > hidden
