# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2025-2026 Patanegra Soft <https://patanegra.com>
"""Secretary HTTP: PWA entry, branding, inference turn, Safe Plan door."""

import base64
import json
import logging
import os
import re
import time
import traceback

from odoo import SUPERUSER_ID, fields, http, _
from odoo.http import request
from werkzeug.utils import redirect
from werkzeug.wrappers import Response

from odoo.addons.pns_base.utils.compat import binary_bytes, check_access

from ..utils.auth import env_for_api_key, extract_api_key
from ..utils.door_user import door_user_payload
from ..utils.branding import icon_bytes, pwa_cache_token, read_branding
from ..utils.sounds import (
    notification_sound_url, resolve_sound_file, sound_mimetype,
)
from ..utils.pwa_ui import _code, pwa_lang, pwa_ui_labels
from ..utils.web_push import vapid_public
from ..utils.screen_html import screen_html, stored_html
from ..utils.secretary_identity import SECRETARY_AGENT_CODE, SECRETARY_DOOR
from ..utils.speakable import speakable_text
from ..utils.walkie_scripts import (
    catalog_block, offered_jobs, take_ask, take_open, with_what_was_said,
)
from ..utils.stt import (
    MAX_AUDIO_BYTES,
    audio_filename,
    decode_audio_b64,
    keep_spoken,
    speech_prompt,
)

_logger = logging.getLogger(__name__)

# What a caller may hand the transcriber as situational vocabulary.
_MAX_HINTS = 24
_HINT_CHARS = 80


def _json(data, status=200):
    resp = Response(
        json.dumps(data, ensure_ascii=False, default=str),
        status=status,
        mimetype='application/json',
    )
    resp.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
    return resp


def _event_text(content):
    """Spoken reply is a string. Engine cards stay out of the walkie line."""
    return content if isinstance(content, str) else ''


def _copy_pick(raw):
    """Forward a pick list only if it already has labels. Do not invent rows.

    An id with no model names nothing, so the model travels when the row
    carries it. The phone needs both to mark the record the user chose.
    """
    if not isinstance(raw, (list, tuple)):
        return []
    out = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        label = item.get('label')
        if not isinstance(label, str):
            continue
        label = label.strip()
        if not label:
            continue
        row = {'label': label}
        ident = item.get('id')
        if ident not in (None, False, ''):
            row['id'] = ident
        model = item.get('model') or item.get('__model')
        if isinstance(model, str) and model:
            row['model'] = model
        out.append(row)
    return out


def _copy_script(raw):
    """Forward a walkie-script open only if it already names a key and a job."""
    if not isinstance(raw, dict):
        return None
    key = raw.get('key')
    job = raw.get('job')
    if not isinstance(key, str) or not isinstance(job, str):
        return None
    key, job = key.strip(), job.strip()
    if not key or job not in ('add', 'edit'):
        return None
    return with_what_was_said({'key': key, 'job': job}, raw.get('said'))


def _status_text(evt):
    """Engine status line. Empty keeps the walkie default on the phone."""
    if not isinstance(evt, dict):
        return ''
    for key in ('message', 'label'):
        raw = evt.get(key)
        if isinstance(raw, str):
            text = raw.strip()
            if text:
                return text
    return ''


def _sse_event(event_name, data_dict):
    payload = json.dumps(data_dict, ensure_ascii=False, default=str)
    return ('event: %s\ndata: %s\n\n' % (event_name, payload)).encode('utf-8')


def _sse_headers():
    return [
        ('Cache-Control', 'no-cache'),
        ('X-Accel-Buffering', 'no'),
    ]


#: Where the worker's cache name is filled in, so the deploy carries it.
SHELL_VERSION_MARK = '{{shell_version}}'


def _draft_record(env, kind, record_id):
    """The record being talked about, ``None`` for a new one.

    ``False`` when it cannot be read: a script over a record this user
    cannot open would be a card full of somebody else's data.
    """
    if not record_id:
        return None
    try:
        record = env[kind.model_name].browse(int(record_id))
        check_access(record, 'write')
        return record if record.exists() else False
    except Exception:
        return False


def _today_said(env):
    """Today as a date and a weekday, in this user's own timezone."""
    try:
        today = fields.Date.context_today(env['res.users'].browse(env.uid))
        return '%s (%s)' % (today, today.strftime('%A'))
    except Exception:
        return ''


def _app_static(*parts):
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(here, 'static', 'src', 'app', *parts)


def _android_apk(key):
    """Path and download name of the app with this key, or None.

    No key is the generic app: the shells already installed ask without one.
    An unknown key gets nothing, never the generic file in its place.
    """
    try:
        return request.env['secretary.phone'].sudo()._secretary_apk(key)
    except Exception:
        return None


def _html_text(value):
    return (
        (value or '')
        .replace('&', '&amp;')
        .replace('<', '&lt;')
        .replace('>', '&gt;')
        .replace('"', '&quot;')
    )


def _pwa_index_html(env):
    """First byte already has the Settings name. Chrome reads title + manifest."""
    path = _app_static('index.html')
    try:
        with open(path, 'r', encoding='utf-8') as handle:
            html = handle.read()
    except IOError:
        return None
    brand = read_branding(env)
    return (
        html
        .replace('{{pwa_name}}', _html_text(brand['short_name']))
        .replace('{{pwa_heading}}', _html_text(brand['name']))
        .replace('{{pwa_host}}', _html_text(brand.get('host') or ''))
        .replace('{{pwa_module_version}}', _html_text(brand.get('module_version') or ''))
        .replace('{{pwa_ver}}', pwa_cache_token(brand))
    )


def _file_response(path, mimetype, extra_headers=None):
    try:
        with open(path, 'rb') as handle:
            data = handle.read()
    except IOError:
        return Response(status=404)
    resp = Response(data, status=200, mimetype=mimetype)
    resp.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
    for key, value in (extra_headers or {}).items():
        resp.headers[key] = value
    return resp


def _pwa_icon_entries(ver):
    icons = []
    for size in (192, 512):
        src = '/secretary/pwa/icon-%s?v=%s' % (size, ver)
        sizes = '%sx%s' % (size, size)
        icons.append({
            'src': src, 'sizes': sizes, 'type': 'image/png', 'purpose': 'any',
        })
    return icons


def _body():
    """Read the JSON once. get_json_data first can eat the stream and leave {}."""
    raw = ''
    try:
        raw = request.httprequest.get_data(as_text=True) or ''
    except Exception:
        raw = ''
    if raw:
        try:
            payload = json.loads(raw)
            if isinstance(payload, dict):
                return payload
        except Exception:
            pass
    jsonrequest = getattr(request, 'jsonrequest', None)
    if isinstance(jsonrequest, dict) and jsonrequest:
        return jsonrequest
    return {}


def _key_in_query():
    """The MCP key in the query is what ends up in the access log."""
    httpreq = getattr(request, 'httprequest', None)
    if httpreq is None:
        return False
    return bool((httpreq.args.get('api_key') or '').strip())


def _photo_of(payload):
    """A photo sent to a pile. Anything else is not a picture.

    The camera file is what the reader needs. It shrinks when the bill
    is posted, not on the way in.
    """
    raw = payload.get('image') if isinstance(payload, dict) else None
    if not isinstance(raw, str):
        return None
    shot = raw.strip()
    if not shot.startswith('data:image/'):
        return None
    return shot


def _attempt_of(payload):
    """The phone's id for one send. Empty when the phone is old."""
    if not isinstance(payload, dict):
        return ''
    raw = payload.get('attempt')
    if not isinstance(raw, str):
        return ''
    token = ''.join(ch for ch in raw if ch.isalnum() or ch in '-_')
    return token[:64]


def _place_of(payload):
    """Latitude and longitude taken with the photo. Missing is fine."""
    if not isinstance(payload, dict):
        return None
    try:
        lat = float(payload.get('lat'))
        lng = float(payload.get('lng'))
    except (TypeError, ValueError):
        return None
    if not (-90.0 <= lat <= 90.0 and -180.0 <= lng <= 180.0):
        return None
    return lat, lng


_TURN_PREFIX = 'S'


def _stamp_request_identity(env=None):
    """Every later log row (tools, LLM) must see Secretary, not Chatboo."""
    try:
        request.mcp_source_channel = SECRETARY_DOOR
        request.mcp_agent_code = SECRETARY_AGENT_CODE
        request.mcp_turn_prefix = _TURN_PREFIX
    except Exception:
        pass


def _bind_turn(env=None):
    """One chip for the walkie utterance. Prefix keeps it off the Chatboo pile."""
    _stamp_request_identity(env)
    try:
        from odoo.addons.pns_ai_mcp.utils.mcp_correlation import start_new_turn
        try:
            return start_new_turn(request, prefix=_TURN_PREFIX)
        except TypeError:
            return start_new_turn(request)
    except Exception:
        _logger.exception('Secretary: could not bind turn')
        return None


def _hear_clip(provider, audio, filename, mime, language, prompt):
    """The provider's driver transcribes. ``no_transcribe`` means try the next one."""
    try:
        from odoo.addons.pns_ai_mcp.lib.llm.drivers import get_llm_driver
        driver = get_llm_driver(provider.protocol)
    except Exception:
        _logger.exception('Secretary: no transcription driver')
        return {'error': 'no_transcribe'}
    model = ''
    named = getattr(provider, 'model_id', None)
    if named and getattr(named, 'name', None):
        model = named.name
    elif getattr(provider, 'model_name', None):
        model = provider.model_name
    try:
        api_key = provider._api_key_for_inference() if hasattr(
            provider, '_api_key_for_inference',
        ) else (provider.sudo().api_key or '')
        driver.initialize({
            'protocol': provider.protocol or '',
            'endpoint': provider.endpoint or '',
            'api_key': api_key or '',
            'model_name': model or '',
            'stt_support': getattr(provider, 'stt_support', None) or 'unknown',
        })
        heard = driver.transcribe(
            audio, filename=filename, mime=mime,
            language=language or '', prompt=prompt or '',
        )
    except Exception:
        _logger.exception('Secretary: transcription driver failed')
        return {'error': 'no_transcribe'}
    if not isinstance(heard, dict):
        return {'error': 'no_transcribe'}
    if heard.get('error'):
        return heard
    body = heard.get('body') if isinstance(heard.get('body'), dict) else {}
    usage = body.get('usage') if isinstance(body.get('usage'), dict) else {}
    return {'text': keep_spoken(body), 'usage': usage}


def _new_turn():
    try:
        from odoo.addons.pns_ai_mcp.utils.mcp_correlation import new_turn_id
        return new_turn_id()
    except Exception:
        return None


def _meter_transcribe(env, provider, usage, text, hint='', ok=True, turn=None):
    """The same cost row as a photo. A failure here must not eat the text."""
    try:
        from odoo.addons.pns_ai_mcp.utils.mcp_logging import normalize_remote_ip
        env['ai.execution.engine'].sudo()._log_llm_inference(
            provider,
            usage or {},
            endpoint='transcribe',
            source_channel=SECRETARY_DOOR,
            user_id=env.uid,
            agent_code=SECRETARY_AGENT_CODE,
            turn=turn or _new_turn(),
            turn_step=1,
            user_prompt=hint or None,
            content_preview=text or '',
            status='ok' if ok else 'error',
            remote_ip=normalize_remote_ip(None),
        )
    except Exception:
        _logger.exception('Secretary: transcribe meter failed')


def _log_door(env, *, user_id, endpoint, summary, user_prompt=None, turn=None):
    """Heartbeat on ai.log through the engine turn. The API key never enters."""
    try:
        log_env = env if env is not None else request.env
        if log_env is None or 'ai.log' not in log_env:
            return
        prompt = user_prompt if isinstance(user_prompt, str) else None
        if prompt:
            prompt = prompt[:480]
        engine = _make_engine(log_env)
        row = getattr(engine, 'log_row', None)
        if row is None:
            if turn:
                engine._turn_corr = turn
            if not getattr(engine, '_turn_corr', None):
                engine._begin_turn()
            row = engine._mcp_log
        row(
            operation_type='read',
            tool_name=endpoint,
            request_type='system',
            user_id=user_id or SUPERUSER_ID,
            user_prompt=prompt,
            result_summary=summary,
            turn=turn,
        )
    except Exception:
        _logger.exception('Secretary: door log failed')


def _client_ip():
    try:
        return (request.httprequest.remote_addr or '').strip()
    except Exception:
        return ''


def _grant_secret(payload=None):
    """The phone's own accreditation secret. Not the walkie key: an MCP client holds that too."""
    raw = ''
    try:
        raw = request.httprequest.headers.get('X-Grant') or ''
    except Exception:
        raw = ''
    if not raw and isinstance(payload, dict):
        raw = payload.get('grant') or ''
    return str(raw).strip()


def _phone_label(facts=None):
    """What the phone is, for the person who accredits it.

    The model and system the phone said, when it said them. Otherwise the
    part of the browser string that names it: Chrome on Android sends
    ``Linux; Android 10; K`` for every phone, so that is only a fallback.
    """
    facts = facts if isinstance(facts, dict) else {}
    named = ' · '.join(
        str(facts.get(key) or '').strip() for key in ('model', 'os')
        if str(facts.get(key) or '').strip()
    )
    if named and str(facts.get('model') or '').strip():
        return ('Secretary · %s' % named)[:120]
    try:
        agent = request.httprequest.headers.get('User-Agent') or ''
    except Exception:
        agent = ''
    match = re.search(r'\(([^)]*)\)', agent)
    inside = (match.group(1) if match else agent).strip()
    return ('Secretary · %s' % inside)[:120] if inside else 'Secretary'


def _phone_facts(payload):
    facts = payload.get('device') if isinstance(payload, dict) else None
    return facts if isinstance(facts, dict) else {}


def _note_phone(env, payload, grant=None):
    """What the phone says about itself goes on its accreditation: it helps to fix it."""
    if not isinstance(payload, dict):
        return
    grant = grant or env['ai.grant']._by_secret(_grant_secret(payload), env.user)
    if not grant:
        return
    facts = _phone_facts(payload)
    try:
        agent = request.httprequest.headers.get('User-Agent') or ''
    except Exception:
        agent = ''
    try:
        with env.cr.savepoint():
            grant._note_device(
                facts, ip=_client_ip(), agent=agent,
                name=_phone_label(facts) if facts.get('model') else '',
            )
    except Exception:
        _logger.exception('Secretary: could not note the phone')


def _accreditation(env, payload=None):
    """This phone's accreditation, as the phone shows it. A phone with none asks for one.

    An unknown secret asks: the new row waits for an AI Administrator,
    unless promiscuous mode lets it in, now or while it waits. A revoked
    one asks again, and that row waits for an administrator whatever the
    mode. ``secret`` goes back only when a row was just opened, and only
    to this phone.
    """
    Grant = env['ai.grant']
    grant = Grant._by_secret(_grant_secret(payload), env.user)
    if grant and grant.state != 'revoked':
        return grant._admit_while_open()._holder_payload()
    grant, raw = Grant._enroll(
        env.user, _phone_label(_phone_facts(payload)), open_door=not grant,
    )
    _note_phone(env, payload, grant)
    out = grant._holder_payload()
    out['secret'] = raw
    return out


def _accredited(env, payload=None):
    """The accreditation that lets this phone accept, or an empty one."""
    grant = env['ai.grant']._by_secret(_grant_secret(payload), env.user)._admit_while_open()
    return grant if grant and grant._usable() else env['ai.grant']


def _hand_key_pin(raw):
    """Ask MCP for the API key behind a temporary PIN. None if this is not a PIN.

    The PIN only hands the key: the phone then asks for its accreditation
    like any other, with that key.
    """
    if not raw or 'ai.mcp.user' not in request.env:
        return None
    env_su = request.env(user=SUPERUSER_ID)
    try:
        result = env_su['ai.mcp.user']._redeem_key_pin(raw, _client_ip())
    except Exception:
        _logger.exception('Secretary: temporary PIN handoff failed')
        return _json({'status': 'error', 'error': 'pin_no_desk'}, 503)
    if result.get('ok') and result.get('api_key'):
        return _json({'status': 'pin', 'api_key': result['api_key']})
    error = result.get('error') or 'invalid'
    if not result.get('counted') and error == 'invalid':
        return None
    status = {
        'blocked': 429,
        'no_desk': 409,
        'mismatch': 409,
        'no_key': 409,
    }.get(error, 401)
    code = {
        'blocked': 'pin_blocked',
        'no_desk': 'pin_no_desk',
        'mismatch': 'pin_mismatch',
        'no_key': 'pin_no_key',
    }.get(error, 'api_key_required')
    return _json({'status': 'error', 'error': code}, status)


def _door_reject(payload, endpoint):
    summary = (
        'Door rejected (credential not recognized)'
        if extract_api_key(payload=payload)
        else 'Door rejected (no credential in the request)'
    )
    _log_door(
        None,
        user_id=SUPERUSER_ID,
        endpoint=endpoint,
        summary=summary,
    )
    _logger.warning('Secretary: %s — %s', endpoint, summary)
    return _json({'status': 'error', 'error': 'api_key_required'}, 401)


def _engine_env(env):
    """Stamp agent + door + turn on the env so every log row inherits them."""
    if env is None:
        return env
    ctx = dict(env.context or {})
    ctx['mcp_agent_code'] = SECRETARY_AGENT_CODE
    ctx['mcp_source_channel'] = SECRETARY_DOOR
    ctx['mcp_turn_prefix'] = _TURN_PREFIX
    _stamp_request_identity(env)
    try:
        from odoo.http import request
        turn = getattr(request, 'mcp_turn', None)
        if turn:
            ctx['mcp_turn'] = turn
    except Exception:
        pass
    return env(context=ctx)


def _make_engine(env):
    """Bind Secretary on the engine: its door, agent and turn prefix."""
    from odoo.addons.pns_ai_mcp.utils.agent_engine import AgentEngine

    return AgentEngine(
        _engine_env(env), source_channel=SECRETARY_DOOR,
        turn_prefix=_TURN_PREFIX, agent_code=SECRETARY_AGENT_CODE,
    )


def _iter_secretary_providers(env, need=None):
    """Chain of the walkie agent, else every active provider that fits."""
    try:
        recs = env['ai.execution.engine'].get_providers_for_agent(
            'pns_secretary', need=need,
        )
    except Exception:
        _logger.debug('secretary: provider chain skipped', exc_info=True)
        return
    for rec in recs:
        yield rec


def _provider_id_for_turn(env, need='conversation'):
    """First provider in the walkie chain that fits this turn.

    No ticks on a provider: text only. A tick limits it. The walkie has
    no picker, so the chain is filtered here and that id is sent explicitly.
    """
    try:
        recs = env['ai.execution.engine'].get_providers_for_agent(
            'pns_secretary', need=need,
        )
    except Exception:
        _logger.debug(
            'secretary: provider chain skipped', exc_info=True,
        )
        return None
    if recs:
        return recs[0].id
    return None


def _speech_hints(env, payload):
    """Vocabulary the clip is likely to contain, for the transcriber.

    Labels only: the records the last answer showed, the ones marked in this
    thread and whatever the caller says is in front of the user, nearest
    last. Sentences from the thread do not go in: a chat transcriber copies
    them into the transcript of the next clip. A label too long to be a name
    is left out rather than cut.
    """
    parts = []
    session = env['secretary.session'].for_user(
        env.user, payload.get('session_id'),
    )
    if session:
        for label in session.shown_labels() + session.marked_labels():
            if len(label) <= _HINT_CHARS:
                parts.append(label)
    hints = payload.get('hints')
    if isinstance(hints, list):
        for hint in hints[:_MAX_HINTS]:
            if isinstance(hint, str) and hint.strip():
                parts.append(hint.strip()[:_HINT_CHARS])
    return speech_prompt(parts)


def _stream_turn(engine, message, history, provider_id=None,
                 prior_query_code=None, prior_query_data=None,
                 prior_domain_codes=None, screen_context_block=None):
    kwargs = {
        'consumer_key': 'secretary',
        'agent_code': SECRETARY_AGENT_CODE,
    }
    if provider_id:
        kwargs['provider_id'] = provider_id
    if prior_query_code:
        kwargs['prior_query_code'] = prior_query_code
    if prior_query_data:
        kwargs['prior_query_data'] = prior_query_data
    if prior_domain_codes:
        kwargs['prior_domain_codes'] = prior_domain_codes
    if screen_context_block:
        kwargs['screen_context_block'] = screen_context_block
    try:
        return engine.run_stream(message, history, None, **kwargs)
    except TypeError:
        for drop in (
            'screen_context_block', 'prior_domain_codes',
            'prior_query_data', 'prior_query_code', 'consumer_key',
        ):
            kwargs.pop(drop, None)
            try:
                return engine.run_stream(message, history, None, **kwargs)
            except TypeError:
                continue
        return engine.run_stream(
            message, history, None,
            agent_code=SECRETARY_AGENT_CODE,
        )


def _events_until_it_breaks(stream):
    """The turn's events, and a last one if the engine dies while closing.

    A turn that already asked for permission or painted a grid has answered;
    if the engine then trips on its way out, throwing that away and saying
    the walkie could not reply loses work the user is waiting on. The break
    travels as an event, with its trace, so the job can keep both.
    """
    try:
        for evt in stream:
            yield evt
    except Exception:
        _logger.exception('Secretary: the turn broke on its way out')
        yield {'event': 'broke', 'trace': traceback.format_exc()}


def _captures_for(env):
    """Every capture kind's card. ``offered``: this user may start one.

    A card of a kind the user may no longer start still paints its old piles.
    """
    from odoo.addons.pns_secretary.models.secretary_capture import capture_models

    cards = []
    kinds = sorted(
        capture_models(env).items(),
        key=lambda pair: (pair[1]._secretary_capture_sequence, pair[0]),
    )
    for code, model in kinds:
        try:
            card = dict(model._capture_card())
            card['offered'] = bool(model._capture_offered(env.user))
            cards.append(card)
        except Exception:
            _logger.exception('Secretary: capture kind %s', code)
    return cards


def _iter_turn(env, message, history, session=None):
    """Yield engine status lines, then one drain dict (answer / cards / failed)."""
    # The user's own words, before the host adds anything to them.
    heard = message
    acc = ''
    error = ''
    cards = []
    seen = set()
    last_query_code = None
    last_query_data = None
    saw_query_data = False
    last_domain_codes = None
    pick = []
    prior_code = None
    prior_data = None
    prior_domains = []
    if session is not None:
        try:
            prior_code = session.last_query_code or None
        except Exception:
            prior_code = None
        try:
            prior_data = session.narrow_query_data(session.get_fresh_query_data())
        except Exception:
            prior_data = None
        try:
            prior_domains = session.get_last_domain_payload()
        except Exception:
            prior_domains = []
        # The tap goes with the sentence, not only into the dataset: the
        # thread keeps the user's own words, the engine hears both.
        try:
            marked = session.marks_sentence()
        except Exception:
            marked = ''
        if marked:
            message = '%s\n\n%s' % (message, marked)
        # Spent with this sentence: the next question starts from the rows the
        # next answer puts on screen, not from a tap the user forgot about.
        try:
            session.forget_marks()
        except Exception:
            pass
        # Not spent with the sentence, unlike a tap: the record written a
        # minute ago is still the one «and add the third floor» is about,
        # however many sentences it takes to finish saying it.
        try:
            written = session.last_record_sentence()
        except Exception:
            written = ''
        if written:
            message = '%s\n\n%s' % (message, written)
    ask = message if isinstance(message, str) else ''
    offered = []
    try:
        offered = env['secretary.draft.kind'].offered_to(env.user)
    except Exception:
        offered = []
    allowed = offered_jobs(offered)
    block = catalog_block(offered)
    if block:
        message = '%s\n\n%s' % (message, block)
    trace = ''
    pid = _provider_id_for_turn(env, 'conversation')
    if not pid:
        error = 'no provider for this turn'
        stream = ()
    else:
        engine = _make_engine(env)
        stream = _events_until_it_breaks(_stream_turn(
            engine, message, history,
            provider_id=pid,
            prior_query_code=prior_code,
            prior_query_data=prior_data,
            prior_domain_codes=prior_domains or None,
        ))
    for evt in stream:
        if not isinstance(evt, dict):
            continue
        ev = evt.get('event') or 'token'
        if ev == 'broke':
            trace = evt.get('trace') or ''
            continue
        copied = _copy_pick(evt.get('pick'))
        if copied:
            pick = copied
        if ev == 'status':
            msg = _status_text(evt)
            if msg:
                yield {'event': 'status', 'message': msg}
            continue
        if ev == 'query_code':
            if evt.get('code'):
                last_query_code = evt['code']
            continue
        if ev == 'query_data':
            if evt.get('data') is not None:
                last_query_data = evt['data']
                saw_query_data = True
            continue
        if ev == 'domain_codes':
            ages = evt.get('ages')
            if isinstance(ages, dict) and ages:
                last_domain_codes = ages
            else:
                last_domain_codes = list(evt.get('codes') or [])
            continue
        piece = _event_text(evt.get('content') or evt.get('message'))
        if ev == 'error' and piece:
            error = piece
        elif ev == 'token' and piece:
            acc += piece
        elif ev == 'replace' and piece:
            acc = piece
        elif ev == 'done' and piece:
            acc = piece
        elif (
            ev == 'verification'
            and evt.get('verification_id')
            and evt['verification_id'] not in seen
        ):
            seen.add(evt['verification_id'])
            cards.append(_phone_card(env, {
                'verification_id': evt.get('verification_id'),
                'title': evt.get('title') or '',
                'plan': evt.get('plan') or [],
                'danger_level': evt.get('danger_level') or 'medium',
            }))
    # A break with nothing to show is a failure; with a card or a table on
    # screen it is not, so the user still gets what the turn did.
    failed = bool(error) or bool(trace and not acc and not cards)
    script = None
    if not failed and not error and isinstance(acc, str):
        acc, script = take_open(acc, allowed)
        if not script:
            said, script = take_ask(ask, offered)
            if said:
                acc = said
        script = with_what_was_said(script, heard)
    if session is not None and not failed:
        try:
            session.remember_engine_reuse(
                query_code=last_query_code,
                query_data=last_query_data if saw_query_data else None,
                domain_codes=last_domain_codes,
            )
        except Exception:
            _logger.exception('Secretary: could not remember engine reuse')
    yield {
        'event': 'drain',
        'answer': error or acc,
        'pending': cards,
        'pick': pick,
        'script': script,
        'failed': failed,
        'trace': trace,
    }


def _session_for(env, payload):
    return env['secretary.session'].get_or_create_for(
        env.user, session_id=(payload or {}).get('session_id'),
    )


def _draft_for_plan(env, verification_id):
    if not verification_id:
        return env['secretary.draft'].browse()
    return env['secretary.draft'].sudo().search([
        ('user_id', '=', env.uid),
        ('verification_id', '=', verification_id),
    ], limit=1)


def _approval_url(env, verification_id):
    """The authorisation in the person's own Odoo, where their session approves it.

    The walkie key is not enough to approve: an MCP client holds the same
    key. The link opens the engine's Authorizations form on that row.
    """
    if not verification_id or 'ai.safe.operation' not in env:
        return ''
    op = env['ai.safe.operation'].sudo().search([
        ('verification_id', '=', verification_id),
        ('user_id', '=', env.uid),
    ], limit=1)
    if not op:
        return ''
    url = '/web#id=%d&model=ai.safe.operation&view_type=form' % op.id
    action = env.ref('pns_ai_mcp.action_ai_safe_operation', raise_if_not_found=False)
    if action:
        url += '&action=%d' % action.id
    return url


def _phone_card(env, card, scripts=None):
    """One waiting authorisation as the phone shows it.

    Never a confirm token: Accept goes through the person's Odoo session,
    which an MCP client holding the walkie key does not have.
    """
    row = dict(card or {})
    row.pop('confirm_token', None)
    vid = row.get('verification_id')
    row['odoo_url'] = _approval_url(env, vid)
    if scripts is None:
        scripts = {vid} if _draft_for_plan(env, vid) else set()
    if vid and vid in scripts:
        row['script'] = True
    return row


def _pending_for_phone(env):
    """The authorisations waiting for this person, as the phone shows them."""
    if 'ai.safe.operation' not in env:
        return []
    items = env['ai.safe.operation'].pending_card_payloads(mint_token=False) or []
    ids = [item.get('verification_id') for item in items if item.get('verification_id')]
    scripts = set(env['secretary.draft'].sudo().search([
        ('user_id', '=', env.uid),
        ('verification_id', 'in', ids),
    ]).mapped('verification_id')) if ids else set()
    return [_phone_card(env, item, scripts) for item in items]


def _record_for_draft(env, draft, records):
    """The one record this script is about, named once."""
    from odoo.addons.pns_ai_mcp.utils.ack_record_card import record_reference

    kind = draft.kind_id
    model = kind.model_name
    for row in records or []:
        if not isinstance(row, dict) or (row.get('model') or '') != model:
            continue
        try:
            rid = int(row.get('id') or 0)
        except (TypeError, ValueError):
            rid = 0
        if not rid:
            continue
        ref = record_reference(env, model, rid) or ''
        if not ref and isinstance(row.get('name'), str):
            ref = row.get('name').strip()
        return {'model': model, 'id': rid, 'name': ref, 'key': kind.key}
    # A write often names no new row. The card already knows which one
    # it was: without this the closing line has nothing to fill.
    rid = int(draft.record_id or 0)
    if not rid:
        return None
    ref = record_reference(env, model, rid) or ''
    return {'model': model, 'id': rid, 'name': ref, 'key': kind.key}


def _written_record(env, ref):
    """The record the card just wrote, for the sentence that closes it.

    The sentence names the column its reference is in, so it needs the
    record and not only the words already read off it.

    The plan applied on another cursor. This request still sees the world
    from before that write (REPEATABLE READ), so the new sequence is not
    here yet. Commit renews the snapshot; waiting would not.
    """
    model = (ref or {}).get('model')
    rid = (ref or {}).get('id')
    if not model or not rid or model not in env:
        return None
    try:
        env.cr.commit()
    except Exception:
        pass
    Model = env[model]
    flush = getattr(Model, 'invalidate_recordset', None) or getattr(
        Model, 'invalidate_cache', None,
    )
    if callable(flush):
        try:
            flush()
        except Exception:
            pass
    try:
        found = Model.sudo().browse(int(rid))
        return found if found.exists() else None
    except Exception:
        return None


def _trace_view(row):
    if not row:
        return None
    trace = row.get('trace') or {}
    out = {
        'text': row.get('content') or '',
        'lines': trace.get('lines') or [],
        'timestamp': row.get('timestamp') or '',
        'title': trace.get('title') or '',
    }
    if trace.get('record'):
        out['record'] = trace['record']
    return out


def _finish_draft(env, draft, session, outcome, record=None):
    """Write the card into the thread, then drop the live row.

    ``done`` keeps the sentence the kind already uses («%s creado») and
    the record, so the phone can put the link under it. ``cancelled``
    drops the card. It does not stay in the thread.

    Shared by the draft door and the confirm door. The confirm door is a
    different class, so this cannot be a method of only one of them: the
    validate call then dies, and the phone reads the crash as a network
    error after the record was already written.
    """
    from ..utils.pwa_ui import draft_done_line

    # The key env often keeps English (MCP). The closing line is a
    # translated field, so without the phone language it stays
    # «Notice {sequence_code} created» on a Spanish walkie.
    env = _phone_env(env)
    draft = draft.with_env(env)
    if session is not None:
        session = session.with_env(env)

    if draft.is_listing:
        draft.sudo().unlink()
        return None

    if outcome == 'cancelled':
        draft.sudo().unlink()
        return None
    lines = draft.filled_lines()
    ref = (record or {}).get('name') or ''
    from ..utils.pwa_ui import _code
    source = draft.kind_id.with_context(lang=False).name or ''
    title = _code(env, source) if source else (draft.kind_id.name or '')
    text = draft_done_line(
        env, draft.kind_id, ref,
        editing=bool(draft.record_id),
        user=env.user,
        httprequest=request.httprequest,
        record=_written_record(env, record),
    )
    if not session:
        draft.sudo().unlink()
        return None
    row = session.append_trace(text, lines, record=record, title=title)
    draft.sudo().unlink()
    return _trace_view(row)


def _settle_plan_resolved_elsewhere(env, session):
    """The card's authorisation may have been resolved on another screen.

    One row in ai.safe.operation is the fact; the toast, Authorizations
    and this card are buttons on it. The card reads the row instead of
    trusting that it still holds a code. Executed closes it as the phone
    confirm does; cancelled, expired or gone drops it as the phone cancel
    does; pending or in flight leaves it alone.
    """
    draft = env['secretary.draft'].open_for(env.user)
    code = (draft.verification_id or '').strip() if draft else ''
    if not code:
        return None
    op = env['ai.safe.operation'].sudo().search(
        [('verification_id', '=', code)], limit=1,
    )
    if op and op.user_id.id != env.uid:
        return None
    if op and not op.executed and op.status in ('pending', 'confirmed'):
        return None
    if op and op.executed:
        from odoo.addons.pns_ai_mcp.utils.verification_ack_records import (
            collect_ack_records,
        )
        # What the execute left written down. Reading it executes nothing.
        try:
            results = json.loads(op.result_info or '[]')
        except ValueError:
            results = []
        if not isinstance(results, list):
            results = []
        records = collect_ack_records(results, env=env)
        record = _record_for_draft(env, draft, records)
        return _finish_draft(env, draft, session, 'done', record=record)
    return _finish_draft(env, draft, session, 'cancelled')


def _drop_open_scripts(env, session=None):
    """The live cards of this user. A cleared or new thread does not inherit them."""
    rows = list(env['secretary.draft'].sudo().search([
        ('user_id', '=', env.user.id),
    ]))
    for rec in rows:
        if session:
            _finish_draft(env, rec, session, 'cancelled')
        elif rec.exists():
            rec.sudo().unlink()


def _list_pair(env, key):
    """The kind and its list, or nothing when this user cannot read it."""
    kind = env['secretary.draft.kind'].by_key(key)
    if not kind or not kind.is_usable():
        return None, None
    try:
        check_access(env[kind.model_name], 'read')
    except Exception:
        return None, None
    spec = kind.listing()
    if not spec:
        return None, None
    return kind, spec


def _csv_of(env, lang):
    """How this session writes a CSV. The decimal of the language picks the separator.

    A comma decimal cannot also split columns, so the separator becomes a
    semicolon. Anything else keeps a comma. The quote character is the one
    the locale pack states; a missing pack still quotes with a double quote.
    """
    decimal = '.'
    sep = ','
    quote = '"'
    try:
        rec = env['res.lang'].sudo()._lang_get(lang) if lang else None
    except Exception:
        rec = None
    if rec:
        decimal = rec.decimal_point or '.'
        sep = ';' if decimal == ',' else ','
    try:
        if 'ai.context' in env:
            pack = env['ai.context'].sudo().get_formatting_conventions(
                user_locale=lang,
            ) or {}
            got = (pack.get('csv_quote') or '').strip()
            if got:
                quote = got
    except Exception:
        pass
    return {'sep': sep, 'decimal': decimal, 'quote': quote}


def _lang_date_formats(env):
    """How this phone writes a day. ISO is tried first, elsewhere."""
    lang = (env.context.get('lang') or '') or (
        env.user.lang if env.user else ''
    )
    if not lang:
        return ()
    try:
        rec = env['res.lang'].sudo()._lang_get(lang)
        fmt = (rec.date_format or '').strip()
    except Exception:
        return ()
    return (fmt,) if fmt else ()


def _list_filled(values, labels):
    """What the splitter sees: ISO days, not the painted date format."""
    from ..utils.list_script import FROM, TO

    filled = dict(labels or {})
    for name in (FROM, TO):
        raw = (values or {}).get(name)
        if raw:
            filled[name] = raw
    return filled


def _list_asked(env, kind, spec):
    """The filter as spoken_fields wants it: names, and a short list of areas."""
    from ..utils.draft_script import options_of
    from ..utils.list_script import heard_fields

    fields = heard_fields(
        spec, _list_relation(env, kind, spec), spec.get('who_also'),
    )
    for field in fields:
        if field.get('type') != 'many2one':
            continue
        filt = {}
        for item in list(spec.get('filters') or []) + list(spec.get('heard') or []):
            if isinstance(item, dict) and item.get('field') == field['name']:
                filt = item
                break
        listed = {
            'domain': filt.get('domain') or [],
            'reads': filt.get('reads') or '',
        }
        rows = options_of(env, kind.model_name, field, listed)
        field['options'] = [row['name'] for row in rows]
        field['choices'] = rows
        field['rows_from'] = listed['domain']
        field['read_as'] = listed['reads']
    return fields


def _list_relation(env, kind, spec):
    who = spec.get('who') or ''
    field = env[kind.model_name]._fields.get(who) if who else None
    return getattr(field, 'comodel_name', None) or ''


def _list_lookup(env, spec, kind):
    from ..utils.draft_script import candidates_for

    asked = {
        field['name']: field
        for field in _list_asked(env, kind, spec)
        if field.get('type') == 'many2one'
    }
    who = spec.get('who') or ''

    def lookup(said, field_name=None):
        field = asked.get(field_name or who)
        if not field:
            return []
        rows, more = candidates_for(
            env, field, said, model=kind.model_name, label=kind.name,
        )
        return rows, more

    return lookup


def _list_cell(record, col):
    from ..utils.draft_script import _reads_as

    try:
        value = record[col['field']]
    except Exception:
        return ''
    if value in (None, False, ''):
        return ''
    reads = col.get('reads') or ''
    try:
        if reads or getattr(value, 'display_name', None):
            if reads:
                return _reads_as(value, reads) or ''
            return value.display_name or ''
    except Exception:
        return ''
    return ' '.join(str(value).split())


def _list_query(draft, kind):
    """The filter as the table will show it, and as a new list can start.

    ``lines`` is what was on the card. ``values`` and ``labels`` are what
    the next list is filled with. A pick is not a table, so it has none.
    """
    from ..utils.list_script import PICKING

    if not draft or not draft.is_listing or draft.kind_id.id != kind.id:
        return None
    body = draft.payload()
    if not body or body.get('picking'):
        return None
    shown = body.get('labels') or {}
    lines = []
    for field in (body.get('script') or {}).get('fields') or []:
        label = field.get('label') or ''
        if not label:
            continue
        lines.append({
            'label': label,
            'value': shown.get(field.get('name')) or '',
        })
    if not lines:
        return None
    values = dict(body.get('values') or {})
    values.pop(PICKING, None)
    labels = draft.labels()
    labels.pop(PICKING, None)
    return {
        'ask': body.get('ask') or '',
        'lines': lines,
        'values': values,
        'labels': labels,
    }


def _batch_block(batch, ids):
    """A billed row answers posted. Anything else is simply missing."""
    for raw in ids or []:
        line = batch._line_of(raw)
        if line and line._billed():
            return 'posted'
    return 'unknown_line'


def _phone_env(env, user=None):
    """The walkie in the language the phone should see.

    Chrome already asks ``pwa_lang``. The kinds used to be read on the
    request env, so an MCP user with no language got the English seed name.
    """
    who = user if user is not None else env.user
    lang = pwa_lang(env, request.httprequest, user=who)
    return env(context=dict(env.context, lang=lang))


def _calendar_html(env):
    """Meetings of this user, from today through 30 days on, oldest first."""
    from datetime import datetime, timedelta

    import pytz

    if 'calendar.event' not in env:
        return '', _('Calendar is not installed.')
    tzname = env.user.tz or 'UTC'
    try:
        tz = pytz.timezone(tzname)
    except Exception:
        tz = pytz.UTC
    now = datetime.now(tz)
    start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    if start.tzinfo is None:
        start = tz.localize(start)
    end = start + timedelta(days=31)

    def as_utc(moment):
        return moment.astimezone(pytz.UTC).replace(tzinfo=None)

    partner = env.user.partner_id
    domain = [
        ('start', '>=', fields.Datetime.to_string(as_utc(start))),
        ('start', '<', fields.Datetime.to_string(as_utc(end))),
    ]
    if partner:
        domain = ['|', ('user_id', '=', env.uid), ('partner_ids', 'in', partner.id)] + domain
    else:
        domain.append(('user_id', '=', env.uid))
    try:
        events = env['calendar.event'].search(domain, order='start, id')
    except Exception:
        return '', _('Calendar is not installed.')
    if not events:
        return '', _('Nothing on the calendar in the next 30 days.')
    from ..utils.list_script import table_html
    rows = []
    for event in events:
        start_dt = fields.Datetime.to_datetime(event.start)
        if not start_dt:
            continue
        local = fields.Datetime.context_timestamp(env.user, start_dt)
        if getattr(event, 'allday', False):
            when = local.strftime('%Y-%m-%d')
        else:
            when = local.strftime('%Y-%m-%d %H:%M')
        rows.append({
            'id': event.id,
            'cells': [when, event.name or ''],
        })
    table = table_html('calendar.event', [
        {'label': _('When')},
        {'label': _('Event'), 'link': True},
    ], rows)
    html = '<h3 class="draft-head">%s</h3>%s' % (_('Calendar'), table)
    return html, ''


def _messages_for_phone(rec):
    """The thread the phone paints.

    An old thread may hold a photo sent inside the chat (``role`` ``scan``).
    The phone no longer sends one and has nothing to paint it with.

    What the phone paints as HTML —a reply with tags, a table— is cleaned
    again here: the row is read as whatever it holds now.
    """
    out = []
    for msg in rec.get_message_list():
        if msg.get('role') == 'scan':
            continue
        row = dict(msg)
        content = row.get('content')
        if row.get('role') == 'assistant' and isinstance(content, str) and '<' in content:
            row['content'] = stored_html(content)
        table = row.get('table')
        if isinstance(table, dict) and table.get('html'):
            row['table'] = dict(table, html=stored_html(table.get('html')))
        out.append(row)
    return out


def _image_mime(data):
    if data.startswith(b'\x89PNG'):
        return 'image/png'
    if data.startswith(b'\xff\xd8'):
        return 'image/jpeg'
    if data.startswith(b'GIF8'):
        return 'image/gif'
    if data.startswith(b'RIFF') and data[8:12] == b'WEBP':
        return 'image/webp'
    return ''


def _image_bytes(env, model, rid, field_name):
    """The picture on this record, if this user may read that binary field.

    The name of the field is the one in the address. It is not a list of
    photo columns. A field that is not binary is not a picture.
    """
    if model not in env:
        return None
    try:
        rec_id = int(rid)
    except (TypeError, ValueError):
        return None
    Model = env[model]
    try:
        check_access(Model, 'read')
    except Exception:
        return None
    field = Model._fields.get(field_name)
    if field is None or field.type != 'binary':
        return None
    rec = Model.browse(rec_id)
    try:
        check_access(rec, 'read')
    except Exception:
        return None
    if not rec.exists():
        return None
    raw = rec[field_name]
    if not raw:
        return None
    if isinstance(raw, str):
        try:
            data = base64.b64decode(raw)
        except Exception:
            return None
    elif isinstance(raw, bytes):
        data = raw
        mime = _image_mime(data)
        if not mime:
            try:
                data = base64.b64decode(raw)
            except Exception:
                return None
    else:
        # Odoo 20 reads a Binary field as a BinaryValue over the bytes.
        data = binary_bytes(raw)
    if not data or len(data) > 4 * 1024 * 1024:
        return None
    mime = _image_mime(data)
    if not mime:
        return None
    return data, mime


class SecretaryController(http.Controller):

    @http.route('/secretary', auth='none', website=False)
    def secretary_to_slash(self, **kw):
        # Scope is /secretary/. /secretary (no slash) is outside it, so
        # Chrome never fires the install prompt and the button does nothing.
        return redirect('/secretary/', code=301)

    @http.route('/secretary/', auth='none', website=False)
    def secretary_entry(self, **kw):
        # Same URL as start_url/scope so Android installs a WebAPK, not a
        # Chrome shortcut (those show as Chrome and cannot be uninstalled).
        html = _pwa_index_html(request.env)
        if html is None:
            return Response(status=404)
        resp = Response(html, status=200, mimetype='text/html')
        resp.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
        return resp

    def _batch_for(self, env, batch_id):
        try:
            bid = int(batch_id or 0)
        except (TypeError, ValueError):
            bid = 0
        batch = env['secretary.scan.batch'].sudo().browse(bid)
        if not batch.exists():
            return batch.browse()
        return batch.mine(env.user)

    @http.route(
        '/secretary/batch', type='http', auth='none', readonly=False,
        methods=['POST'], csrf=False, cors='*', website=False,
    )
    def batch_open(self, **kw):
        """A folded card of photos. Reading starts as each photo arrives."""
        payload = _body()
        env = env_for_api_key(payload=payload)
        if env is None:
            return _door_reject(payload, 'secretary_batch')
        env = _phone_env(env)
        session = _session_for(env, payload)
        # The Android shell's offline outbox (versionCode 44 and before) opens
        # its pile with no kind, and what it keeps are ticket photos.
        kind = str(payload.get('kind') or 'tickets')
        batch = env['secretary.scan.batch'].open_for(env.user, session, kind)
        if not batch:
            return _json({'status': 'error', 'error': 'not_offered'})
        session.append_batch(batch.id, kind)
        env.cr.commit()
        return _json({
            'status': 'ok',
            'batch_id': batch.id,
            'session_id': session.id,
        })

    @http.route(
        '/secretary/batch/choose', type='http', auth='none', readonly=False,
        methods=['POST'], csrf=False, cors='*', website=False,
    )
    def batch_choose(self, **kw):
        """The phone picked one of the choices a row offered."""
        payload = _body()
        env = env_for_api_key(payload=payload)
        if env is None:
            return _door_reject(payload, 'secretary_batch')
        env = _phone_env(env)
        batch = self._batch_for(env, payload.get('batch_id'))
        if not batch:
            return _json({'status': 'error', 'error': 'unknown_batch'})
        line = batch._line_of(payload.get('line_id'))
        model = batch._capture_model()
        if not line or model is None or line._billed():
            return _json({'status': 'error', 'error': 'unknown_line'})
        if not model.sudo()._capture_choose(line, str(payload.get('key') or ''), payload.get('value')):
            return _json({'status': 'error', 'error': 'not_asked'})
        env.cr.commit()
        return _json(dict(
            batch.phone_payload(extract_api_key() or ''),
            status='ok',
        ))

    @http.route(
        '/secretary/batch/deliver', type='http', auth='none', readonly=False,
        methods=['POST'], csrf=False, cors='*', website=False,
    )
    def batch_deliver(self, **kw):
        """Odoo on a card. Its kind says which of the named rows it takes.

        Handing the rows over writes in Odoo, so only an accredited phone
        does it. The photos stay in the batch until then.
        """
        payload = _body()
        env = env_for_api_key(payload=payload)
        if env is None:
            return _door_reject(payload, 'secretary_batch')
        env = _phone_env(env)
        grant = _accredited(env, payload)
        if not grant:
            return _json({
                'status': 'error',
                'error': 'not_accredited',
                'accreditation': _accreditation(env, payload),
            })
        grant._touch()
        batch = self._batch_for(env, payload.get('batch_id'))
        model = batch._capture_model() if batch else None
        if not batch or model is None:
            return _json({'status': 'error', 'error': 'unknown_batch'})
        ids = set()
        for raw in payload.get('line_ids') or []:
            try:
                ids.add(int(raw))
            except (TypeError, ValueError):
                continue
        lines = batch.line_ids.filtered(lambda row: row.id in ids and not row._billed())
        lines = model.sudo()._capture_sendable(lines)
        if not lines:
            return _json({'status': 'error', 'error': 'empty'})
        out = model.sudo()._capture_deliver(batch, lines) or {}
        sig = str(payload.get('sig') or '')
        batch.sudo().write({'delivered_sig': sig})
        env.cr.commit()
        out.update(batch.phone_payload(extract_api_key() or ''))
        out.update({'status': 'ok', 'delivered_sig': sig})
        return _json(out)

    @http.route(
        '/secretary/batch/add', type='http', auth='none', readonly=False,
        methods=['POST'], csrf=False, cors='*', website=False,
    )
    def batch_add(self, **kw):
        payload = _body()
        env = env_for_api_key(payload=payload)
        if env is None:
            return _door_reject(payload, 'secretary_batch')
        env = _phone_env(env)
        batch = self._batch_for(env, payload.get('batch_id'))
        if not batch:
            return _json({'status': 'error', 'error': 'unknown_batch'})
        shot = _photo_of(payload)
        if not shot:
            return _json({'status': 'error', 'error': 'no_image'})
        line = batch.add_line(shot, _place_of(payload), _attempt_of(payload))
        env.cr.commit()
        batch.kick()
        return _json({
            'status': 'ok',
            'line': line.phone_row(extract_api_key() or ''),
        })

    @http.route(
        '/secretary/batch/place', type='http', auth='none', readonly=False,
        methods=['POST'], csrf=False, cors='*', website=False,
    )
    def batch_place(self, **kw):
        """The fix arrived after the photo. One pin, if the row has none."""
        payload = _body()
        env = env_for_api_key(payload=payload)
        if env is None:
            return _door_reject(payload, 'secretary_batch')
        env = _phone_env(env)
        batch = self._batch_for(env, payload.get('batch_id'))
        if not batch:
            return _json({'status': 'error', 'error': 'unknown_batch'})
        place = _place_of(payload)
        if not place:
            return _json({'status': 'error', 'error': 'no_place'})
        line = batch.pin_later(payload.get('line_id'), place[0], place[1])
        if not line:
            return _json({'status': 'error', 'error': 'unknown_line'})
        env.cr.commit()
        return _json(dict(
            batch.phone_payload(extract_api_key() or ''),
            status='ok',
        ))

    @http.route(
        '/secretary/batch/status', type='http', auth='none', readonly=False,
        methods=['POST'], csrf=False, cors='*', website=False,
    )
    def batch_status(self, **kw):
        payload = _body()
        env = env_for_api_key(payload=payload)
        if env is None:
            return _door_reject(payload, 'secretary_batch')
        env = _phone_env(env)
        batch = self._batch_for(env, payload.get('batch_id'))
        if not batch:
            return _json({'status': 'error', 'error': 'unknown_batch'})
        return _json(dict(
            batch.phone_payload(extract_api_key() or ''),
            status='ok',
        ))

    @http.route(
        '/secretary/batch/reread', type='http', auth='none', readonly=False,
        methods=['POST'], csrf=False, cors='*', website=False,
    )
    def batch_reread(self, **kw):
        """Read one stored photo again. The picture is not uploaded twice."""
        payload = _body()
        env = env_for_api_key(payload=payload)
        if env is None:
            return _door_reject(payload, 'secretary_batch')
        env = _phone_env(env)
        batch = self._batch_for(env, payload.get('batch_id'))
        if not batch:
            return _json({'status': 'error', 'error': 'unknown_batch'})
        ids = payload.get('line_ids')
        if not ids:
            one = payload.get('line_id')
            ids = [one] if one else []
        lines = batch.reread_lines(ids)
        if not lines:
            return _json({'status': 'error', 'error': _batch_block(batch, ids)})
        env.cr.commit()
        batch.kick()
        return _json(dict(
            batch.phone_payload(extract_api_key() or ''),
            status='ok',
        ))

    @http.route(
        '/secretary/batch/cancel', type='http', auth='none', readonly=False,
        methods=['POST'], csrf=False, cors='*', website=False,
    )
    def batch_cancel(self, **kw):
        """Stop a read that is still going. The photo and the note stay."""
        payload = _body()
        env = env_for_api_key(payload=payload)
        if env is None:
            return _door_reject(payload, 'secretary_batch')
        env = _phone_env(env)
        batch = self._batch_for(env, payload.get('batch_id'))
        if not batch:
            return _json({'status': 'error', 'error': 'unknown_batch'})
        ids = payload.get('line_ids')
        if not ids:
            one = payload.get('line_id')
            ids = [one] if one else []
        if not batch.cancel_lines(ids):
            return _json({'status': 'error', 'error': 'unknown_line'})
        env.cr.commit()
        return _json(dict(
            batch.phone_payload(extract_api_key() or ''),
            status='ok',
        ))

    @http.route(
        '/secretary/batch/turn', type='http', auth='none', readonly=False,
        methods=['POST'], csrf=False, cors='*', website=False,
    )
    def batch_turn(self, **kw):
        """Store one photo already turned. The reading stays as it was."""
        payload = _body()
        env = env_for_api_key(payload=payload)
        if env is None:
            return _door_reject(payload, 'secretary_batch')
        env = _phone_env(env)
        batch = self._batch_for(env, payload.get('batch_id'))
        if not batch:
            return _json({'status': 'error', 'error': 'unknown_batch'})
        shot = _photo_of(payload)
        line = batch.turn_shot(payload.get('line_id'), shot)
        if not line:
            return _json({'status': 'error', 'error': _batch_block(batch, [payload.get('line_id')])})
        env.cr.commit()
        return _json(dict(
            batch.phone_payload(extract_api_key() or ''),
            status='ok',
        ))

    @http.route(
        '/secretary/batch/reshoot', type='http', auth='none', readonly=False,
        methods=['POST'], csrf=False, cors='*', website=False,
    )
    def batch_reshoot(self, **kw):
        """Replace one photo and read it again. The spoken note stays."""
        payload = _body()
        env = env_for_api_key(payload=payload)
        if env is None:
            return _door_reject(payload, 'secretary_batch')
        env = _phone_env(env)
        batch = self._batch_for(env, payload.get('batch_id'))
        if not batch:
            return _json({'status': 'error', 'error': 'unknown_batch'})
        shot = _photo_of(payload)
        line = batch.replace_shot(payload.get('line_id'), shot, _place_of(payload))
        if not line:
            return _json({'status': 'error', 'error': _batch_block(batch, [payload.get('line_id')])})
        env.cr.commit()
        batch.kick()
        return _json(dict(
            batch.phone_payload(extract_api_key() or ''),
            status='ok',
        ))

    @http.route(
        '/secretary/batch/drop', type='http', auth='none', readonly=False,
        methods=['POST'], csrf=False, cors='*', website=False,
    )
    def batch_drop(self, **kw):
        """Drop one photo from the pile. Other photos stay."""
        payload = _body()
        env = env_for_api_key(payload=payload)
        if env is None:
            return _door_reject(payload, 'secretary_batch')
        env = _phone_env(env)
        batch = self._batch_for(env, payload.get('batch_id'))
        if not batch:
            return _json({'status': 'error', 'error': 'unknown_batch'})
        ids = payload.get('line_ids')
        if not ids:
            one = payload.get('line_id')
            ids = [one] if one else []
        if not batch.drop_lines(ids):
            return _json({'status': 'error', 'error': _batch_block(batch, ids)})
        env.cr.commit()
        return _json(dict(
            batch.phone_payload(extract_api_key() or ''),
            status='ok',
        ))

    @http.route(
        '/secretary/batch/note', type='http', auth='none', readonly=False,
        methods=['POST'], csrf=False, cors='*', website=False,
    )
    def batch_note(self, **kw):
        """A spoken note on one photo. The photo is not read again."""
        payload = _body()
        env = env_for_api_key(payload=payload)
        if env is None:
            return _door_reject(payload, 'secretary_batch')
        env = _phone_env(env)
        batch = self._batch_for(env, payload.get('batch_id'))
        if not batch:
            return _json({'status': 'error', 'error': 'unknown_batch'})
        line = batch.add_note(payload.get('line_id'), payload.get('text'))
        if not line:
            return _json({'status': 'error', 'error': _batch_block(batch, [payload.get('line_id')])})
        env.cr.commit()
        return _json(dict(
            batch.phone_payload(extract_api_key() or ''),
            status='ok',
        ))

    @http.route(
        '/secretary/batch/link', type='http', auth='none', readonly=False,
        methods=['POST'], csrf=False, cors='*', website=False,
    )
    def batch_link(self, **kw):
        """One row dropped onto another. The card's kind says what that means."""
        payload = _body()
        env = env_for_api_key(payload=payload)
        if env is None:
            return _door_reject(payload, 'secretary_batch')
        env = _phone_env(env)
        batch = self._batch_for(env, payload.get('batch_id'))
        model = batch._capture_model() if batch else None
        if not batch or model is None:
            return _json({'status': 'error', 'error': 'unknown_batch'})
        line, why = model.sudo()._capture_link(
            batch, payload.get('line_id'), payload.get('target_id'),
        )
        if not line:
            return _json({'status': 'error', 'error': why or 'unknown_line'})
        env.cr.commit()
        key = extract_api_key() or ''
        out = dict(batch.phone_payload(key), status='ok')
        home = line.batch_id
        if home != batch:
            out['dest'] = home.phone_payload(key)
        return _json(out)

    @http.route(
        '/secretary/batch/unlink', type='http', auth='none', readonly=False,
        methods=['POST'], csrf=False, cors='*', website=False,
    )
    def batch_unlink(self, **kw):
        """Take that drop off again."""
        payload = _body()
        env = env_for_api_key(payload=payload)
        if env is None:
            return _door_reject(payload, 'secretary_batch')
        env = _phone_env(env)
        batch = self._batch_for(env, payload.get('batch_id'))
        model = batch._capture_model() if batch else None
        if not batch or model is None:
            return _json({'status': 'error', 'error': 'unknown_batch'})
        line, why = model.sudo()._capture_unlink(batch, payload.get('line_id'))
        if not line:
            return _json({'status': 'error', 'error': why or 'unknown_line'})
        env.cr.commit()
        return _json(dict(
            batch.phone_payload(extract_api_key() or ''),
            status='ok',
        ))

    @http.route(
        '/secretary/batch/<int:batch_id>/line/<int:line_id>',
        type='http', auth='none', readonly=False, methods=['POST'], csrf=False, cors='*',
        website=False,
    )
    def batch_line_image(self, batch_id, line_id, **kw):
        if _key_in_query():
            return Response(status=401)
        env = env_for_api_key(payload=_body())
        if env is None:
            return Response(status=401)
        batch = self._batch_for(env, batch_id)
        if not batch:
            return Response(status=404)
        line = batch.line_ids.filtered(lambda row: row.id == line_id)[:1]
        raw = (line.image or '') if line else ''
        if not isinstance(raw, str) or ',' not in raw:
            return Response(status=404)
        header, b64 = raw.split(',', 1)
        mime = 'image/jpeg'
        if 'image/png' in header:
            mime = 'image/png'
        elif 'image/webp' in header:
            mime = 'image/webp'
        try:
            body = base64.b64decode(b64)
        except Exception:
            return Response(status=404)
        resp = Response(body, status=200, mimetype=mime)
        resp.headers['Cache-Control'] = 'no-store'
        return resp

    @http.route(
        '/secretary/android/version', type='http', auth='none',
        methods=['GET'], csrf=False, cors='*', website=False,
    )
    def android_version(self, key='', **kw):
        """The versionCode inside the APK this server hands out. Not the module."""
        from ..utils.apk_version import version_code_from_apk

        apk = _android_apk(key)
        if not apk:
            return Response(status=404)
        code = version_code_from_apk(apk['path'])
        body = json.dumps({'versionCode': code})
        resp = Response(body, status=200, mimetype='application/json')
        resp.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
        return resp

    @http.route(
        '/secretary/android/app.apk', type='http', auth='none',
        methods=['GET'], csrf=False, website=False,
    )
    def android_apk(self, key='', **kw):
        """The APK with this Odoo's origin inside, so the app opens here at once."""
        from ..utils.apk_stamp import stamp_origin
        from ..utils.base_host import origin_from_base_url

        apk = _android_apk(key)
        if not apk:
            return Response(status=404)
        try:
            with open(apk['path'], 'rb') as handle:
                data = handle.read()
        except IOError:
            return Response(status=404)
        base = request.env['ir.config_parameter'].sudo().get_param('web.base.url')
        data = stamp_origin(data, origin_from_base_url(base))
        resp = Response(data, status=200, mimetype='application/vnd.android.package-archive')
        resp.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
        resp.headers['Content-Disposition'] = 'attachment; filename="%s"' % apk['filename']
        return resp

    @http.route(
        '/secretary/sw.js', type='http', auth='none',
        methods=['GET'], csrf=False, cors='*',
    )
    def secretary_sw(self, **kw):
        """The worker, stamped with the walkie files and the icon counter.

        The Odoo module version is not in the stamp. A grid change must
        not tell the phone there is a new app. A change in these files,
        or a new icon in Settings, renames the cache and the update
        button still offers it. The APK keeps its own versionCode.
        """
        try:
            with open(_app_static('sw.js'), 'r', encoding='utf-8') as handle:
                source = handle.read()
        except IOError:
            return Response(status=404)
        brand = read_branding(request.env)
        resp = Response(
            source.replace(SHELL_VERSION_MARK, pwa_cache_token(brand)),
            status=200, mimetype='application/javascript',
        )
        resp.headers['Service-Worker-Allowed'] = '/secretary/'
        resp.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
        return resp

    @http.route(
        '/secretary/app.css', type='http', auth='none',
        methods=['GET'], csrf=False, cors='*',
    )
    def secretary_css(self, **kw):
        return _file_response(_app_static('css', 'app.css'), 'text/css')

    @http.route(
        '/secretary/fab-menu-layout.js', type='http', auth='none',
        methods=['GET'], csrf=False, cors='*',
    )
    def secretary_fab_layout_js(self, **kw):
        return _file_response(
            _app_static('js', 'fab-menu-layout.js'), 'application/javascript',
        )

    @http.route(
        '/secretary/app.js', type='http', auth='none',
        methods=['GET'], csrf=False, cors='*',
    )
    def secretary_js(self, **kw):
        return _file_response(
            _app_static('js', 'app.js'), 'application/javascript',
        )

    @http.route(
        '/secretary/odoo.png', type='http', auth='none',
        methods=['GET'], csrf=False, cors='*',
    )
    def secretary_odoo_icon(self, **kw):
        return _file_response(_app_static('odoo.png'), 'image/png')

    def _fold_at(self, env):
        """From how many rows a table folds. 0 means it never folds."""
        from ..utils.row_limits import limit_of

        cap = limit_of(env, 'fold')
        return cap or 0

    def _warn_delay_seconds(self, env):
        """Seconds before a spoken warning. Zero is immediate."""
        from ..utils.warn_delay import warn_delay_seconds

        return warn_delay_seconds(env)

    def _talk_beat_seconds(self, env):
        """Seconds for one talk-witness pulse. Decimals are allowed."""
        from ..utils.talk_beat import talk_beat_seconds

        return talk_beat_seconds(env)

    def _pwa_locale(self, env, user=None):
        lang = pwa_lang(env, request.httprequest, user=user)
        return {
            'lang': lang,
            'ui': pwa_ui_labels(env, request.httprequest, user=user),
            'csv': _csv_of(env, lang),
        }

    @http.route(
        '/secretary/pwa/branding', type='http', auth='none',
        methods=['GET'], csrf=False, cors='*',
    )
    def pwa_branding(self, **kw):
        pin_env = env_for_api_key()
        env = pin_env if pin_env is not None else request.env
        user = pin_env.user if pin_env is not None else None
        brand = read_branding(env)
        ver = brand['version']
        locale = self._pwa_locale(env, user=user)
        payload = {
            'status': 'ok',
            'name': brand['name'],
            'short_name': brand['short_name'],
            'version': ver,
            'icon_192': '/secretary/pwa/icon-192?v=%s' % ver,
            'lang': locale['lang'],
            'ui': locale['ui'],
            'csv': locale['csv'],
            'host': brand.get('host') or '',
            'module_version': brand.get('module_version') or '',
            'shell': pwa_cache_token(brand),
            'notification_sound': notification_sound_url(ver),
            'fold_at': self._fold_at(env),
            'warn_delay_seconds': self._warn_delay_seconds(env),
            'talk_beat_seconds': self._talk_beat_seconds(env),
        }
        payload.update(door_user_payload(user))
        payload['vapid_public'] = vapid_public(env)
        return _json(payload)

    @http.route(
        '/secretary/phone/seen', type='http', auth='none', readonly=False,
        methods=['POST'], csrf=False, cors='*', website=False,
    )
    def phone_seen(self, **kw):
        """What shell this phone is running. Written on open, not on the button."""
        payload = _body()
        env = env_for_api_key(payload=payload)
        if env is None:
            return _door_reject(payload, 'secretary_phone')
        row = env['secretary.phone'].sudo().note(
            env.user,
            payload.get('device') or '',
            payload.get('model') or '',
            payload.get('shell') or '',
            apk=payload.get('apk') or 0,
            apk_name=payload.get('apk_name') or '',
            hardware=bool(payload.get('hardware')),
            apk_key=payload.get('apk_key') or '',
        )
        return _json({
            'status': 'ok',
            'behind': bool(row and row.behind),
        })

    @http.route(
        '/secretary/pwa/manifest', type='http', auth='none',
        methods=['GET'], csrf=False, cors='*',
    )
    def pwa_manifest(self, **kw):
        brand = read_branding(request.env)
        ver = brand['version']
        payload = {
            'id': '/secretary/',
            'name': brand['name'],
            'short_name': brand['short_name'],
            'description': brand['name'],
            'start_url': '/secretary/',
            'scope': '/secretary/',
            'display': 'standalone',
            'prefer_related_applications': False,
            'background_color': '#1a1a2e',
            'theme_color': '#875A7B',
            'icons': _pwa_icon_entries(ver),
        }
        resp = _json(payload)
        resp.headers['Content-Type'] = 'application/manifest+json'
        return resp

    def _icon_response(self, size):
        data = icon_bytes(request.env, size=size)
        if not data:
            return Response(status=404)
        resp = Response(data, status=200, mimetype='image/png')
        resp.headers['Cache-Control'] = 'no-cache'
        return resp

    @http.route(
        '/secretary/sounds/<string:name>', type='http', auth='none',
        methods=['GET'], csrf=False, cors='*',
    )
    def secretary_sound(self, name, **kw):
        path = resolve_sound_file(name)
        if not path:
            return Response(status=404)
        return _file_response(path, sound_mimetype(name))

    @http.route(
        '/secretary/image', type='http', auth='none', readonly=False,
        methods=['POST'], csrf=False, cors='*',
    )
    def secretary_image(self, **kw):
        """One picture the reply pointed at. The bytes are not in the reply."""
        payload = _body()
        env = env_for_api_key(payload=payload)
        if env is None:
            return Response(status=401)
        found = _image_bytes(
            env,
            (payload.get('model') or '').strip(),
            payload.get('id'),
            (payload.get('field') or '').strip(),
        )
        if not found:
            return Response(status=404)
        data, mime = found
        resp = Response(data, status=200, mimetype=mime)
        resp.headers['Cache-Control'] = 'private, max-age=300'
        return resp

    @http.route(
        '/secretary/remote_image', type='http', auth='none', readonly=False,
        methods=['POST'], csrf=False, cors='*',
    )
    def secretary_remote_image(self, **kw):
        """A picture from another site, fetched by Odoo for this phone.

        The phone never calls that site. Odoo fetches it only from a host the
        URL policy allows, and hands back a plain raster.
        """
        from odoo.addons.pns_ai_mcp.utils.remote_image import (
            fetch_image_bytes,
            reencode_image,
        )
        payload = _body()
        env = env_for_api_key(payload=payload)
        if env is None:
            return Response(status=401)
        policy = env['ai.url.whitelist']
        picture = reencode_image(fetch_image_bytes(
            (payload.get('url') or '').strip(), policy.may_show_remote_image,
        ))
        if not picture:
            return Response(status=404)
        data, mime = picture
        resp = Response(data, status=200, mimetype=mime)
        resp.headers['Cache-Control'] = 'private, max-age=3600'
        resp.headers['X-Content-Type-Options'] = 'nosniff'
        return resp

    @http.route(
        '/secretary/pwa/icon-192', type='http', auth='none',
        methods=['GET'], csrf=False, cors='*',
    )
    def pwa_icon_192(self, **kw):
        return self._icon_response(192)

    @http.route(
        '/secretary/pwa/icon-512', type='http', auth='none',
        methods=['GET'], csrf=False, cors='*',
    )
    def pwa_icon_512(self, **kw):
        return self._icon_response(512)

    @http.route(
        '/secretary/calendar', type='http', auth='none', readonly=False,
        methods=['POST'], csrf=False, cors='*', website=False,
    )
    def calendar(self, **kw):
        payload = _body()
        env = env_for_api_key(payload=payload)
        if env is None:
            return _door_reject(payload, 'secretary_calendar')
        env = _phone_env(env)
        rec = env['secretary.session'].get_or_create_for(
            env.user, session_id=payload.get('session_id'),
        )
        if not rec:
            return _json({'status': 'error', 'error': 'session_missing'})
        html, empty = _calendar_html(env)
        if html:
            rec.append_table(html, 'calendar')
        return _json({
            'status': 'ok',
            'session_id': rec.id,
            'html': html,
            'empty': empty,
            'key': 'calendar',
        })

    @http.route(
        '/secretary/session', type='http', auth='none', readonly=False,
        methods=['GET', 'POST'], csrf=False, cors='*', website=False,
    )
    def session_get(self, session_id=None, **kw):
        is_post = request.httprequest.method == 'POST'
        payload = _body() if is_post else {}
        env = env_for_api_key(payload=payload)
        # Burn the PIN only once this request is actually going to let them in.
        key_pin = payload.get('key_pin') if is_post else None
        pin_user = env.user if env is not None and key_pin else None
        if env is None and is_post:
            handed = _hand_key_pin(extract_api_key(payload=payload))
            if handed is not None:
                return handed
        if env is None:
            if is_post:
                return _door_reject(payload, 'secretary_session')
            return _json({'status': 'error', 'error': 'api_key_required'}, 401)
        env = _phone_env(env)
        accreditation = _accreditation(env, payload) if is_post else None
        if is_post:
            _note_phone(env, payload)
        sid = payload.get('session_id') if payload else session_id
        Session = env['secretary.session']
        rec = Session.get_or_create_for(env.user, sid or None)
        if is_post and payload.get('action') == 'clear':
            _drop_open_scripts(env, rec)
            rec.delete_owned(env.user)
            rec = Session.create_fresh(env.user)
            _log_door(
                env,
                user_id=env.uid,
                endpoint='secretary_session',
                summary='Thread cleared',
            )
        else:
            rec.adopt_batches()
            rec.note_opened()
            try:
                _settle_plan_resolved_elsewhere(env, rec)
            except Exception:
                _logger.exception('Secretary: could not settle the open card')
            if is_post:
                _log_door(
                    env,
                    user_id=env.uid,
                    endpoint='secretary_session',
                    summary='Session opened',
                )
        locale = self._pwa_locale(env, user=env.user)
        payload = {
            'status': 'ok',
            'session_id': rec.id,
            'name': rec.name,
            'messages': _messages_for_phone(rec),
            'lang': locale['lang'],
            'ui': locale['ui'],
            'csv': locale['csv'],
        }
        if accreditation is not None:
            payload['accreditation'] = accreditation
        payload.update(door_user_payload(env.user))
        Job = env['secretary.turn.job']
        live = Job.live_for_session(rec)
        if live:
            payload['job'] = live.live_payload()
        else:
            last = Job.sudo().search([
                ('session_id', '=', rec.id),
            ], order='id desc', limit=1)
            if last and last.state in ('done', 'error', 'cancelled'):
                payload['job_done'] = last.done_payload()
        try:
            payload['pending'] = _pending_for_phone(env)
        except Exception:
            payload['pending'] = []
        try:
            payload['drafts'] = env['secretary.draft.kind'].offered_to(env.user)
        except Exception:
            payload['drafts'] = []
        payload['captures'] = _captures_for(env)
        payload['calendar'] = 'calendar.event' in env
        # The card being dictated, down the same pipe as the turn being
        # thought. One way back for the two of them: a cold start, a phone
        # coming out of a pocket and an ordinary look at the thread all
        # find what was left half said, without a moment of their own.
        try:
            open_draft = env['secretary.draft'].open_for(env.user)
            state = open_draft.payload() if open_draft else {}
            if state:
                payload['draft'] = state
            elif open_draft:
                # Its kind or its record is gone: the card would open onto
                # nothing and ask for the whole thing again.
                open_draft.sudo().unlink()
            listing = env['secretary.draft'].listing_for(env.user)
            listed = listing.payload() if listing else {}
            if listed:
                payload['listing'] = listed
            elif listing:
                listing.sudo().unlink()
        except Exception:
            _logger.exception('Secretary: could not read the open draft')
        # So the pencil can open the obvious one without being described.
        try:
            payload['last_record'] = rec.get_last_record()
        except Exception:
            payload['last_record'] = {}
        if key_pin and pin_user is not None and 'ai.mcp.user' in env:
            env['ai.mcp.user'].sudo()._consume_key_pin(key_pin, pin_user)
        return _json(payload)

    @http.route(
        '/secretary/sessions', type='http', auth='none', readonly=False,
        methods=['GET', 'POST'], csrf=False, cors='*', website=False,
    )
    def sessions_list(self, **kw):
        payload = _body() if request.httprequest.method == 'POST' else {}
        env = env_for_api_key(payload=payload)
        if env is None:
            return _json({'status': 'error', 'error': 'api_key_required'}, 401)
        rows = env['secretary.session'].list_for_user(env.user)
        return _json({
            'status': 'ok',
            'sessions': [rec.list_payload() for rec in rows],
        })

    @http.route(
        '/secretary/draft/script', type='http', auth='none', readonly=False,
        methods=['POST'], csrf=False, cors='*', website=False,
    )
    def draft_script(self, **kw):
        """Open the card for this kind, and say where it stands.

        The script is read off the model rather than kept on the phone: the
        day the form of this instance asks for one more thing, the script
        asks for it too, instead of ending in a refusal after the user has
        done all the talking. What has been answered so far is a row here,
        Coming back to the app carries on. Choosing a record from the
        button starts that card again.
        """
        payload = _body()
        env = env_for_api_key(payload=payload)
        if env is None:
            return _door_reject(payload, 'secretary_draft')
        env = _phone_env(env)
        kind = env['secretary.draft.kind'].by_key(payload.get('key'))
        if not kind or not kind.is_usable():
            return _json({'status': 'error', 'error': 'unknown_kind'})
        # Change starts on the select card, empty. Nothing is written: the
        # row would be an add, and the next sentence would create one.
        if payload.get('finding'):
            from ..utils.draft_script import script_for

            job = (
                'list-select' if kind.template_for('list-select') else 'edit'
            )
            return _json({
                'status': 'ok',
                'finding': True,
                'key': kind.key,
                'script': script_for(env, kind, job=job),
            })
        record = _draft_record(env, kind, payload.get('record_id'))
        if record is False:
            return _json({'status': 'error', 'error': 'unknown_record'})
        rid = record.id if record is not None else 0
        # The button starts this card. Coming back to the app is the other
        # door (the row is still there). Opening a record again is not
        # carrying on with what was half said last time.
        fresh = bool(rid)
        previous = env['secretary.draft'].open_for(env.user)
        left = None
        same = (
            previous
            and previous.kind_id.id == kind.id
            and previous.record_id == rid
        )
        if previous and (not same or fresh):
            left = _finish_draft(
                env, previous, _session_for(env, payload), 'cancelled',
            )
        draft = env['secretary.draft'].start_for(
            env.user, kind, record_id=rid, fresh=fresh,
        )
        body = dict({'status': 'ok'}, **draft.payload())
        if left:
            body['left'] = left
        return _json(body)

    @http.route(
        '/secretary/list/open', type='http', auth='none', readonly=False,
        methods=['POST'], csrf=False, cors='*', website=False,
    )
    def list_open(self, **kw):
        """The filter, already filled. Kept as a row so the shell can watch it.

        ``pick`` is edit-find: the same filter, then one row, then Accept.
        A list without it is every match, with a link on the code.
        """
        payload = _body()
        env = env_for_api_key(payload=payload)
        if env is None:
            return _door_reject(payload, 'secretary_list')
        env = _phone_env(env)
        kind, spec = _list_pair(env, payload.get('key'))
        if not kind:
            return _json({'status': 'error', 'error': 'unknown_kind'})
        from ..utils.list_script import PICKING

        # The button starts this list. The row from last time is not it,
        # and clearing the chat does not remove that row.
        previous = env['secretary.draft'].open_for(env.user)
        if previous:
            _finish_draft(
                env, previous, _session_for(env, payload), 'cancelled',
            )
        draft = env['secretary.draft'].start_for(
            env.user, kind, listing=True, fresh=True,
        )
        # The button starts empty. The loupe on a table is the other
        # door: the same filter, already filled, so only what changes
        # has to be said. A pick is never that door.
        seed_values = payload.get('values') if isinstance(
            payload.get('values'), dict,
        ) else None
        seed_labels = payload.get('labels') if isinstance(
            payload.get('labels'), dict,
        ) else None
        if seed_values and not payload.get('pick'):
            kept = {
                name: seed_values[name]
                for name in seed_values if name != PICKING
            }
            named = {
                name: seed_labels[name]
                for name in (seed_labels or {}) if name != PICKING
            }
            draft.keep(
                values=kept, labels=named, choices=[], touched=True,
            )
        else:
            draft.keep(values={}, labels={}, choices=[], touched=False)
        # Defaults land first; picking is not a filter.
        draft.payload()
        values = dict(draft.values())
        if payload.get('pick'):
            values[PICKING] = True
        else:
            values.pop(PICKING, None)
        draft.keep(values=values)
        return _json(dict(draft.payload(), status='ok'))

    @http.route(
        '/secretary/list/say', type='http', auth='none', readonly=False,
        methods=['POST'], csrf=False, cors='*', website=False,
    )
    def list_say(self, **kw):
        """A sentence against the filter. The card comes back with it on."""
        payload = _body()
        env = env_for_api_key(payload=payload)
        if env is None:
            return _door_reject(payload, 'secretary_list')
        env = _phone_env(env)
        kind, spec = _list_pair(env, payload.get('key'))
        if not kind:
            return _json({'status': 'error', 'error': 'unknown_kind'})
        from ..utils.list_script import FROM, TO, as_iso_day, choose, place
        from odoo.addons.pns_ai_mcp.utils.spoken_fields import split_sentence

        draft = env['secretary.draft'].mine(env.user, payload.get('draft_id'))
        if not draft or not draft.is_listing or draft.kind_id.id != kind.id:
            draft = env['secretary.draft'].start_for(
                env.user, kind, listing=True,
            )
        values = draft.values()
        labels = draft.labels()
        chose = payload.get('chose') if isinstance(payload.get('chose'), dict) else {}
        said = (payload.get('said') or '').strip()
        heard = []
        choices = []
        if chose.get('field'):
            values, labels = choose(spec, values, labels, {
                'id': chose.get('id'), 'name': chose.get('name') or '',
                'field': chose.get('field') or '',
            })
            heard = ['__chose__']
        elif said:
            asked = _list_asked(env, kind, spec)
            spoken = split_sentence(
                env,
                asked,
                said,
                today=_today_said(env),
                agent_code=SECRETARY_AGENT_CODE,
                filled=_list_filled(values, labels),
            )
            formats = _lang_date_formats(env)
            for name in (FROM, TO):
                if name not in spoken:
                    continue
                day = as_iso_day(spoken[name], formats)
                if day:
                    spoken[name] = day
                else:
                    spoken.pop(name, None)
            values, labels, choices, heard = place(
                spec, values, labels, spoken, _list_lookup(env, spec, kind),
                env,
            )
        if heard:
            draft.keep(
                values=values, labels=labels, choices=choices, touched=True,
            )
        body = dict(draft.payload(), status='ok', heard=heard)
        return _json(body)

    @http.route(
        '/secretary/list/run', type='http', auth='none', readonly=False,
        methods=['POST'], csrf=False, cors='*', website=False,
    )
    def list_run(self, **kw):
        """The rows. Read, not written.

        A pick returns ``{id, name}`` lines (the code). A list returns
        the table, with the first cell opening the record in Odoo.
        """
        payload = _body()
        env = env_for_api_key(payload=payload)
        if env is None:
            return _door_reject(payload, 'secretary_list')
        kind, spec = _list_pair(env, payload.get('key'))
        if not kind:
            return _json({'status': 'error', 'error': 'unknown_kind'})
        from ..utils.list_script import (
            PICKING, domain_of, is_picking, picked_rows, table_html,
        )

        draft = env['secretary.draft'].mine(env.user, payload.get('draft_id'))
        if draft and draft.is_listing and draft.kind_id.id == kind.id:
            values = draft.values()
        else:
            values = payload.get('values') if isinstance(payload.get('values'), dict) else {}
        from ..utils.row_limits import limit_of

        picking = is_picking(values) or bool(payload.get('pick'))
        cap = limit_of(env, 'list')
        empty = (
            {'status': 'ok', 'rows': [], 'more': False, 'limit': cap or 0, 'picking': True}
            if picking else
            {'status': 'ok', 'html': '', 'more': False, 'limit': cap or 0}
        )
        Model = env[kind.model_name]
        when = spec['when']
        who = spec.get('who') or ''
        if when not in Model._fields or (who and who not in Model._fields):
            return _json(empty)
        when_type = Model._fields[when].type
        try:
            found = Model.search(
                domain_of(
                    spec, kind.fixed_values(), values, when_type=when_type,
                ),
                limit=(cap + 1) if cap else None,
                order='%s desc, id desc' % when,
            )
        except Exception:
            _logger.exception('Secretary: list could not be read')
            return _json(empty)
        more = cap is not None and len(found) > cap
        shown = found[:cap] if cap else found
        rows = []
        for rec in shown:
            rows.append({
                'id': rec.id,
                'cells': [_list_cell(rec, col) for col in spec['columns']],
            })
        if picking:
            return _json({
                'status': 'ok',
                'rows': picked_rows(rows),
                'more': more,
                'limit': cap or 0,
                'picking': True,
            })
        html = table_html(kind.model_name, spec['columns'], rows)
        query = _list_query(draft, kind)
        tid = (payload.get('table_id') or '').strip()
        tid = _session_for(env, payload).write_table(tid, html, kind.key, query)
        body = {
            'status': 'ok',
            'html': html,
            'key': kind.key,
            'table_id': tid,
            'more': more,
            'limit': cap or 0,
        }
        if query:
            body['query'] = query
        return _json(body)

    @http.route(
        '/secretary/draft/find', type='http', auth='none', readonly=False,
        methods=['POST'], csrf=False, cors='*', website=False,
    )
    def draft_find(self, **kw):
        """Which record of this kind is being talked about.

        A list to pick from, never one chosen here: opening the wrong one
        is a write on somebody else's record that reads as authorised.
        """
        payload = _body()
        env = env_for_api_key(payload=payload)
        if env is None:
            return _door_reject(payload, 'secretary_draft')
        env = _phone_env(env)
        kind = env['secretary.draft.kind'].by_key(payload.get('key'))
        if not kind or not kind.is_usable():
            return _json({'status': 'error', 'error': 'unknown_kind'})
        from ..utils.draft_script import find_records

        rows, more = find_records(env, kind, (payload.get('said') or '').strip())
        return _json({'status': 'ok', 'rows': rows, 'more': more})

    @http.route(
        '/secretary/draft/say', type='http', auth='none', readonly=False,
        methods=['POST'], csrf=False, cors='*', website=False,
    )
    def draft_say(self, **kw):
        """A sentence against the card, or one row picked off a list.

        Nothing of the real record is written here. What the sentence did
        is written on the draft before answering, so a phone that switched
        away mid-sentence comes back to the result and not to the question:
        there is no retry to get right, only a state to read.
        """
        payload = _body()
        env = env_for_api_key(payload=payload)
        if env is None:
            return _door_reject(payload, 'secretary_draft')
        draft = env['secretary.draft'].mine(env.user, payload.get('draft_id'))
        if not draft:
            return _json({'status': 'error', 'error': 'unknown_draft'})
        state = draft.payload()
        if not state:
            return _json({'status': 'error', 'error': 'unknown_kind'})
        from ..utils.draft_script import resolve
        from ..utils.proposals import propose
        from odoo.addons.pns_ai_mcp.utils.spoken_fields import split_sentence

        script = state['script']
        values = dict(state['values'])
        labels = dict(state['labels'])
        chose = payload.get('chose') if isinstance(payload.get('chose'), dict) else {}
        said = (payload.get('said') or '').strip()
        spoken = {}
        if chose.get('field'):
            # Tapped off a list that was on the card. The same answer the
            # sentence would have produced, without the sentence.
            values[chose['field']] = chose.get('id')
            labels[chose['field']] = chose.get('name') or ''
        elif said:
            spoken = split_sentence(
                env, script['fields'], said,
                # Without it, «next Wednesday» is a phrase and not a day.
                today=_today_said(env),
                agent_code=SECRETARY_AGENT_CODE,
                # What is on the card already, so «el comercial es fulano,
                # no mengano» reads as changing it and not as a name.
                filled=labels,
            )
        values['__labels__'] = labels
        values, labels, choices = resolve(env, script, values, spoken)
        if chose.get('field'):
            # The list it came off is answered and does not belong on the
            # card any more; the others are still waiting.
            fresh = {one['field'] for one in choices} | {chose['field']}
            choices = [
                one for one in state['choices']
                if one.get('field') not in fresh
                and not values.get(one.get('field'))
            ] + [one for one in choices if one['field'] != chose['field']]
        # Still empty and the script says it can be proposed: the AI does,
        # and the list only comes out when it is not sure.
        values, labels, choices, proposed = propose(
            env, script, state['values'], (values, labels, choices),
            draft.proposed(), SECRETARY_AGENT_CODE,
            spoken=spoken, said=said, chose=chose.get('field') or '',
            fixed=draft.kind_id.fixed_values(),
        )
        # The plan goes first, and in its own transaction. This request
        # then locks the draft. The other way round deadlocks with confirm.
        code = (draft.verification_id or '').strip()
        drop = bool(code and draft.plan_missing(script, values))
        if drop:
            draft.delete_pending_row(code)
        draft.keep(
            values=values, labels=labels, choices=choices, touched=True,
            verification_id=False if drop else None, proposed=proposed,
        )
        # The card as it stands now, in the one shape it has everywhere:
        # what the sentence did is read the same by the phone answering the
        # call and by the app shell asking from outside it.
        return _json(dict(
            draft.payload(),
            status='ok',
            heard=list(spoken.keys()) if said else ['__chose__'],
        ))

    @http.route(
        '/secretary/draft/state', type='http', auth='none', readonly=False,
        methods=['POST'], csrf=False, cors='*', website=False,
    )
    def draft_state(self, **kw):
        """How the card being dictated stands, without the whole thread.

        The session answer carries it too, for the cold start. This one is
        for coming back to the app, where repainting the conversation to
        find out about the card would be paying for the wrong thing.
        """
        payload = _body()
        env = env_for_api_key(payload=payload)
        if env is None:
            return _door_reject(payload, 'secretary_draft')
        trace = None
        session = None
        try:
            session = _session_for(env, payload)
            trace = _settle_plan_resolved_elsewhere(env, session)
        except Exception:
            _logger.exception('Secretary: could not settle the open card')
        draft = env['secretary.draft'].open_for(env.user)
        state = draft.payload() if draft else {}
        if draft and not state:
            draft.sudo().unlink()
        listing = env['secretary.draft'].listing_for(env.user)
        listed = listing.payload() if listing else {}
        if listing and not listed:
            listing.sudo().unlink()
        out = {'status': 'ok', 'draft': state, 'listing': listed}
        if trace:
            out['trace'] = trace
            out['session_id'] = session.id
        return _json(out)

    @http.route(
        '/secretary/draft/done', type='http', auth='none', readonly=False,
        methods=['POST'], csrf=False, cors='*', website=False,
    )
    def draft_done(self, **kw):
        """One line for a script that just became a record.

        The long card the engine writes is the right answer to a sentence
        nobody knew the shape of. Here the shape was on screen the whole
        time —it is the script, read back— so repeating it is reading the
        user their own dictation. What is not on screen is the reference
        the instance just gave it, and that is the whole line.
        """
        payload = _body()
        env = env_for_api_key(payload=payload)
        if env is None:
            return _door_reject(payload, 'secretary_draft')
        draft = env['secretary.draft'].mine(env.user, payload.get('draft_id'))
        if not draft:
            return _json({'status': 'error', 'error': 'unknown_draft'})
        kind = draft.kind_id
        model = (payload.get('model') or '').strip() or kind.model_name
        # The plan can write more than the one record the script is about.
        # Naming any of them «Aviso» would be naming the wrong thing.
        if model != kind.model_name:
            return _json({'status': 'error', 'error': 'other_record'})
        rid = int(payload.get('record_id') or draft.record_id or 0)
        if not rid:
            return _json({'status': 'error', 'error': 'unknown_record'})
        record = _record_for_draft(env, draft, [{
            'model': model, 'id': rid,
        }])
        session = _session_for(env, payload)
        trace = _finish_draft(env, draft, session, 'done', record=record)
        if not trace:
            return _json({'status': 'error', 'error': 'unknown_draft'})
        return _json({
            'status': 'ok',
            'text': trace['text'],
            'record': trace.get('record') or record,
            'trace': trace,
            'session_id': session.id,
        })

    @http.route(
        '/secretary/draft/close', type='http', auth='none', readonly=False,
        methods=['POST'], csrf=False, cors='*', website=False,
    )
    def draft_close(self, **kw):
        """Cancelled, or finished with. The row goes; nothing else does."""
        payload = _body()
        env = env_for_api_key(payload=payload)
        if env is None:
            return _door_reject(payload, 'secretary_draft')
        draft = env['secretary.draft'].mine(env.user, payload.get('draft_id'))
        trace = None
        session = None
        if draft:
            session = _session_for(env, payload)
            trace = _finish_draft(env, draft, session, 'cancelled')
        out = {'status': 'ok'}
        if trace:
            out['trace'] = trace
            out['session_id'] = session.id
        return _json(out)

    @http.route(
        '/secretary/draft/clear', type='http', auth='none', readonly=False,
        methods=['POST'], csrf=False, cors='*', website=False,
    )
    def draft_clear(self, **kw):
        """One field, emptied. The card comes back without it."""
        payload = _body()
        env = env_for_api_key(payload=payload)
        if env is None:
            return _door_reject(payload, 'secretary_draft')
        draft = env['secretary.draft'].mine(env.user, payload.get('draft_id'))
        if not draft:
            return _json({'status': 'error', 'error': 'unknown_draft'})
        body = draft.clear_field(payload.get('field') or '')
        if not body:
            return _json({'status': 'error', 'error': 'unknown_draft'})
        return _json(dict(body, status='ok'))

    @http.route(
        '/secretary/draft/create', type='http', auth='none', readonly=False,
        methods=['POST'], csrf=False, cors='*', website=False,
    )
    def draft_create(self, **kw):
        """The finished draft, as a plan for the user to authorise.

        The same card any other write goes through: what is about to be
        created is read before it is created, here too.
        """
        payload = _body()
        env = env_for_api_key(payload=payload)
        if env is None:
            return _door_reject(payload, 'secretary_draft')
        draft = env['secretary.draft'].mine(env.user, payload.get('draft_id'))
        if not draft:
            return _json({'status': 'error', 'error': 'unknown_draft'})
        try:
            return self._propose_draft(env, draft)
        except Exception as exc:
            # A traceback is a 500, and a 500 arrives on the phone as
            # «try again» with the reason thrown away. Said here, it is
            # the sentence on the card.
            _logger.exception(
                'Secretary: draft %s could not be proposed',
                draft.kind_id.key if draft.kind_id else draft.id,
            )
            return _json({'status': 'error', 'error': str(exc)})

    def _propose_draft(self, env, draft):
        from odoo.addons.pns_ai_mcp.controllers.safe_plan import request_safe_plan

        ready = draft.proposal()
        if ready.get('error') == 'unknown_kind':
            return _json({'status': 'error', 'error': 'unknown_kind'})
        if ready.get('missing'):
            # Nothing left to authorise. The previous proposal described
            # the card before this, and Accept would write that.
            draft.discard_pending_plan()
            return _json({
                'status': 'error',
                'error': 'incomplete',
                'missing': ready['missing'],
            })
        if ready.get('error'):
            return _json({'status': 'error', 'error': ready['error']})
        result = request_safe_plan(
            env,
            ready['steps'],
            title=ready.get('title') or '',
            tool_name='secretary_draft',
            replace_verification_id=(draft.verification_id or '').strip() or None,
        )
        # It refuses for good reasons —a field it will not write empty, a
        # permission— and the reason is the only useful thing on screen.
        # Read as a success, the script closed and nothing ever appeared.
        if not (result or {}).get('success'):
            # Accept would still write the previous steps. The card no
            # longer says that, so the proposal goes with the refusal.
            if (draft.verification_id or '').strip():
                draft.discard_pending_plan()
            return _json({
                'status': 'error',
                'error': (result or {}).get('error') or 'refused',
            })
        _log_door(
            env,
            user_id=env.uid,
            endpoint='secretary_draft',
            summary='Draft proposed: %s' % (draft.kind_id.key or ''),
        )
        # Same id when this card already had an authorisation. The steps
        # are whatever the card says now.
        draft.keep(verification_id=(result or {}).get('verification_id') or 0)
        return _json(
            {'status': 'ok', 'plan': result, 'draft_id': draft.id},
        )

    @http.route(
        '/secretary/flavour', type='http', auth='none', readonly=False,
        methods=['POST'], csrf=False, cors='*', website=False,
    )
    def flavour_set(self, **kw):
        """The tap on the badge. The server decides, the phone reports.

        What comes back is the mode in force, not the one asked for: a user
        who does not administer AI here stays on the plain side even if the
        request says otherwise, and the badge repaints itself from the
        answer.
        """
        payload = _body()
        env = env_for_api_key(payload=payload)
        if env is None:
            return _door_reject(payload, 'secretary_flavour')
        now = env.user.set_secretary_flavour(payload.get('flavour'))
        _log_door(
            env,
            user_id=env.uid,
            endpoint='secretary_flavour',
            summary='Walkie mode: %s' % now,
        )
        return _json({
            'status': 'ok',
            'flavour': now,
            'ai_allowed': env.user._secretary_may_use_ai(),
        })

    @http.route(
        '/secretary/prefs', type='http', auth='none', readonly=False,
        methods=['POST'], csrf=False, cors='*', website=False,
    )
    def prefs_set(self, **kw):
        """The drawer Accept. Layout and sounds live on the user."""
        payload = _body()
        env = env_for_api_key(payload=payload)
        if env is None:
            return _door_reject(payload, 'secretary_prefs')
        now = env.user.set_secretary_prefs(
            layout=payload.get('fab_layout'),
            sounds=payload.get('sounds'),
            card_compact=payload.get('card_compact'),
            icon_px=payload.get('icon_px'),
        )
        _log_door(
            env,
            user_id=env.uid,
            endpoint='secretary_prefs',
            summary='Walkie prefs: %s' % now.get('fab_layout'),
        )
        out = {'status': 'ok'}
        out.update(now)
        return _json(out)

    @http.route(
        '/secretary/sessions/create', type='http', auth='none', readonly=False,
        methods=['POST'], csrf=False, cors='*', website=False,
    )
    def sessions_create(self, **kw):
        payload = _body()
        env = env_for_api_key(payload=payload)
        if env is None:
            return _door_reject(payload, 'secretary_sessions')
        old = env['secretary.session'].for_user(env.user, payload.get('session_id'))
        _drop_open_scripts(env, old)
        rec = env['secretary.session'].create_fresh(env.user)
        _log_door(
            env,
            user_id=env.uid,
            endpoint='secretary_sessions',
            summary='Session created',
        )
        return _json({
            'status': 'ok',
            'session_id': rec.id,
            'name': rec.name,
            'messages': _messages_for_phone(rec),
        })

    @http.route(
        '/secretary/sessions/delete', type='http', auth='none', readonly=False,
        methods=['POST'], csrf=False, cors='*', website=False,
    )
    def sessions_delete(self, **kw):
        payload = _body()
        env = env_for_api_key(payload=payload)
        if env is None:
            return _door_reject(payload, 'secretary_sessions')
        Session = env['secretary.session']
        try:
            wanted_id = int(payload.get('session_id'))
        except (TypeError, ValueError):
            return _json({'success': False, 'error': 'not_found'})
        rec = Session.sudo().browse(wanted_id)
        if not rec.exists():
            return _json({'success': False, 'error': 'not_found'})
        if not rec.delete_owned(env.user):
            return _json({'success': False, 'error': 'forbidden'})
        _log_door(
            env,
            user_id=env.uid,
            endpoint='secretary_sessions',
            summary='Session deleted',
        )
        return _json({'status': 'ok', 'deleted_id': wanted_id})

    @http.route(
        '/secretary/sessions/delete_all', type='http', auth='none', readonly=False,
        methods=['POST'], csrf=False, cors='*', website=False,
    )
    def sessions_delete_all(self, **kw):
        """Every thread this user owns. Their own, never anybody else's."""
        payload = _body()
        env = env_for_api_key(payload=payload)
        if env is None:
            return _door_reject(payload, 'secretary_sessions')
        _drop_open_scripts(env)
        count = env['secretary.session'].delete_all_owned(env.user)
        _log_door(
            env,
            user_id=env.uid,
            endpoint='secretary_sessions',
            summary='All sessions deleted (%s)' % count,
        )
        return _json({'status': 'ok', 'deleted': count})

    def _tail_job(self, registry, job_id, session_id, ready=''):
        """SSE that only reads the job. Closing the phone does not stop it.

        ``ready`` is the note for a turn that ends without words, already in
        the user's language, so the Android shell does not carry its own.
        """

        def _terminal(row):
            state, _status, reply, speak, pend_raw, pick_raw, script_raw, err, prompt = row
            pending = []
            pick = []
            script = None
            try:
                pending = json.loads(pend_raw) if pend_raw else []
            except (ValueError, TypeError):
                pending = []
            try:
                pick = json.loads(pick_raw) if pick_raw else []
            except (ValueError, TypeError):
                pick = []
            try:
                raw = json.loads(script_raw) if script_raw else None
            except (ValueError, TypeError):
                raw = None
            script = _copy_script(raw)
            if state == 'cancelled':
                return _sse_event('cancelled', {
                    'status': 'cancelled',
                    'session_id': session_id,
                    'reply': reply or '',
                })
            if state == 'error':
                shown = err or reply or ''
                return _sse_event('error', {
                    'status': 'error',
                    'error': 'engine_error',
                    'message': shown,
                    'reply': shown,
                    'reply_speak': speak or '',
                    'ready': ready,
                    'session_id': session_id,
                    'pending': pending,
                    'pick': pick,
                })
            return _sse_event('done', {
                'status': 'ok',
                'session_id': session_id,
                'message': prompt or '',
                'reply': reply or '',
                'reply_speak': speak or '',
                'ready': ready,
                'pending': pending,
                'pick': pick,
                'script': script,
            })

        def generate():
            last_status = None
            deadline = time.time() + 600
            last_activity = time.time()
            yield _sse_event('meta', {
                'job_id': job_id,
                'session_id': session_id,
            })
            while True:
                row = None
                try:
                    with registry.cursor() as cr:
                        cr.execute(
                            'SELECT state, status_text, reply, reply_speak, '
                            'pending_json, pick_json, script_json, error, prompt '
                            'FROM secretary_turn_job WHERE id=%s',
                            (job_id,),
                        )
                        row = cr.fetchone()
                except Exception:
                    row = None
                if row:
                    state, status = row[0], row[1] or ''
                    if status and status != last_status:
                        last_status = status
                        last_activity = time.time()
                        yield _sse_event('status', {'message': status})
                    if state in ('done', 'error', 'cancelled'):
                        yield _terminal(row)
                        return
                if time.time() > deadline:
                    return
                if time.time() - last_activity >= 15:
                    yield b': keepalive\n\n'
                    last_activity = time.time()
                time.sleep(0.3)

        return Response(
            generate(),
            mimetype='text/event-stream',
            direct_passthrough=True,
            headers=_sse_headers(),
        )

    def _job_for_user(self, env, job_id):
        try:
            rid = int(job_id)
        except (TypeError, ValueError):
            return None
        job = env['secretary.turn.job'].sudo().browse(rid)
        if not job.exists() or job.user_id.id != env.uid:
            return None
        return job

    @http.route(
        '/secretary/turn', type='http', auth='none', readonly=False,
        methods=['POST'], csrf=False, cors='*', website=False,
    )
    def turn(self, **kw):
        payload = _body()
        env = env_for_api_key(payload=payload)
        if env is None:
            return _door_reject(payload, 'secretary_turn')
        turn = _bind_turn(env)
        message = (payload.get('message') or '').strip()
        if not message:
            _log_door(
                env,
                user_id=env.uid,
                endpoint='secretary_turn',
                summary='Empty turn',
                turn=turn,
            )
            return _json({'status': 'error', 'error': 'empty_message'}, 400)
        Session = env['secretary.session']
        rec = Session.get_or_create_for(
            env.user, session_id=payload.get('session_id'),
        )
        if not rec:
            return _json({'status': 'error', 'error': 'session_missing'}, 404)
        # Rows the user tapped on in the answer. They travel with the
        # sentence, not inside it: the engine gets them as its dataset.
        rec.remember_marks(payload.get('refs'))
        Job = env['secretary.turn.job']
        live = Job.live_for_user(env.user)
        if live:
            _log_door(
                env,
                user_id=env.uid,
                endpoint='secretary_turn',
                summary='Turn busy',
                turn=turn,
            )
            return _json({
                'status': 'ok',
                'job_id': live.id,
                'session_id': live.session_id.id,
            })
        job = Job.enqueue(
            env.user, rec, message, replace_last=bool(payload.get('replace')),
        )
        env.cr.commit()
        if job.state in ('queued',):
            job.spawn()
        _log_door(
            env,
            user_id=env.uid,
            endpoint='secretary_turn',
            summary='Turn queued',
            user_prompt=message,
            turn=turn,
        )
        return _json({
            'status': 'ok',
            'job_id': job.id,
            'session_id': rec.id,
        })

    @http.route(
        '/secretary/turn/tail', type='http', auth='none', readonly=False,
        methods=['POST'], csrf=False, cors='*', website=False,
    )
    def turn_tail(self, **kw):
        payload = _body()
        env = env_for_api_key(payload=payload)
        if env is None:
            return _json({'status': 'error', 'error': 'api_key_required'}, 401)
        job = self._job_for_user(env, payload.get('job_id'))
        if job is None:
            return _json({'status': 'error', 'error': 'not_found'}, 404)
        ready = _code(_phone_env(env), 'Reply ready.')
        return self._tail_job(env.registry, job.id, job.session_id.id, ready)

    @http.route(
        '/secretary/turn/live', type='http', auth='none', readonly=False,
        methods=['POST'], csrf=False, cors='*', website=False,
    )
    def turn_live(self, **kw):
        """Which turn is running for whoever holds this key, if any.

        Asked by the app shell on its way out, so it can listen to a turn
        it never saw the number of. The number is given by the server a
        second or two after the button is released, which is exactly when
        Android freezes the page: reading it off the page meant poking a
        web view that may already be beyond reach, and saying nothing when
        it was. Here it is asked where it was decided.
        """
        payload = _body()
        env = env_for_api_key(payload=payload)
        if env is None:
            return _json({'status': 'error', 'error': 'api_key_required'}, 401)
        live = env['secretary.turn.job'].live_for_user(env.user)
        return _json({'status': 'ok', 'job_id': live.id if live else 0})

    @http.route(
        '/secretary/turn/cancel', type='http', auth='none', readonly=False,
        methods=['POST'], csrf=False, cors='*', website=False,
    )
    def turn_cancel(self, **kw):
        payload = _body()
        env = env_for_api_key(payload=payload)
        if env is None:
            return _json({'status': 'error', 'error': 'api_key_required'}, 401)
        job = self._job_for_user(env, payload.get('job_id'))
        if job is None:
            return _json({'status': 'error', 'error': 'not_found'}, 404)
        job.request_cancel()
        return _json({'status': 'ok', 'job_id': job.id})

    @http.route(
        '/secretary/push/subscribe', type='http', auth='none', readonly=False,
        methods=['POST'], csrf=False, cors='*', website=False,
    )
    def push_subscribe(self, **kw):
        payload = _body()
        env = env_for_api_key(payload=payload)
        if env is None:
            return _json({'status': 'error', 'error': 'api_key_required'}, 401)
        rec = env['secretary.push.subscription'].remember(
            env.user,
            payload.get('endpoint'),
            payload.get('p256dh'),
            payload.get('auth'),
        )
        if not rec:
            return _json({'status': 'error', 'error': 'bad_subscription'}, 400)
        return _json({'status': 'ok'})

    @http.route(
        '/secretary/transcribe', type='http', auth='none', readonly=False,
        methods=['POST'], csrf=False, cors='*', website=False,
    )
    def transcribe(self, **kw):
        """One hold → one clip. Chrome SpeechRecognition is not used."""
        payload = _body()
        env = env_for_api_key(payload=payload)
        if env is None:
            return _door_reject(payload, 'secretary_transcribe')
        # One clip, one turn: every skip, the failure and the text share it.
        turn = _new_turn()
        raw = decode_audio_b64(payload.get('audio') or '')
        if not raw:
            _log_door(
                env,
                user_id=env.uid,
                endpoint='secretary_transcribe',
                turn=turn,
                summary='Empty audio',
            )
            return _json({'status': 'error', 'error': 'empty_audio'}, 400)
        if len(raw) > MAX_AUDIO_BYTES:
            _log_door(
                env,
                user_id=env.uid,
                endpoint='secretary_transcribe',
                turn=turn,
                summary='Audio too large',
            )
            return _json({'status': 'error', 'error': 'audio_too_large'}, 413)
        mime = (payload.get('mime') or '').strip()
        hint = _speech_hints(env, payload)
        provider = None
        result = {'error': 'no_transcribe'}
        last_fail = None
        for rec in _iter_secretary_providers(env, need='audio'):
            heard = _hear_clip(
                rec,
                raw,
                audio_filename(mime),
                mime,
                payload.get('lang') or env.lang or '',
                hint,
            )
            if heard.get('error'):
                # Cannot hear, or the provider answered with an error: the
                # next Audio row takes the same clip. Stopping on the first
                # error left the phone with «provider returned error» while
                # a later row could still hear it.
                why = heard.get('error')
                if why != 'no_transcribe':
                    last_fail = (rec, heard)
                _log_door(
                    env,
                    user_id=env.uid,
                    endpoint='secretary_transcribe',
                    turn=turn,
                    summary='Audio provider skipped: %s (%s)' % (rec.name, why),
                )
                continue
            provider = rec
            result = heard
            break
        if provider is None and last_fail:
            rec, heard = last_fail
            shown = heard.get('error') or ''
            if shown in ('no_endpoint', 'requests_missing', 'bad_stt_payload'):
                shown = str(_('Speech error.'))
            _meter_transcribe(
                env, rec, heard.get('usage') or {}, shown, ok=False, turn=turn,
            )
            return _json({
                'status': 'error',
                'error': 'transcribe_failed',
                'message': shown,
            }, 502)
        if provider is None:
            shown = str(_('This provider cannot transcribe audio.'))
            _log_door(
                env,
                user_id=env.uid,
                endpoint='secretary_transcribe',
                turn=turn,
                summary=shown,
            )
            return _json({
                'status': 'error',
                'error': 'no_stt',
                'message': shown,
            }, 503)
        text = (result.get('text') or '').strip()
        _meter_transcribe(
            env, provider, result.get('usage') or {}, text, hint=hint, turn=turn,
        )
        return _json({'status': 'ok', 'text': text})


def _keep_what_was_written(session, records):
    """The record the write produced, as what «change it» will mean next.

    What is said after a write is almost always about the record it just
    produced, and a phone has no screen to point at it with: without this,
    «add that the lift is on the third floor» is a sentence about nothing.
    """
    rows = [row for row in (records or []) if isinstance(row, dict)]
    if not rows:
        return
    last = rows[-1]
    try:
        session.remember_record({
            'model': last.get('model'),
            'id': last.get('id'),
            'label': last.get('name') or '',
        })
    except Exception:
        pass  # the ack on screen matters more than the memory of it


class SecretaryVerificationController(http.Controller):
    """Safe Plan door for the PWA: the carnet holder resolves their own plans.

    The model never confirms: these are separate human requests, carrying the
    same MCP API key as ``/secretary/turn``.
    """

    def _owned(self, env, verification_id):
        """Only the operation owner. No admin escalation through this door."""
        if not verification_id:
            return None, 'missing_id'
        verification = env['ai.safe.operation'].sudo().search(
            [('verification_id', '=', verification_id)], limit=1,
        )
        if not verification:
            return None, 'not_found'
        if verification.user_id.id != env.uid:
            _logger.warning(
                'Secretary: user %s tried to resolve verification %s owned by %s',
                env.uid, verification_id, verification.user_id.id,
            )
            return None, 'forbidden'
        ctx = dict(env.context or {})
        lang = (ctx.get('lang') or getattr(env.user, 'lang', None) or '')
        if isinstance(lang, str) and lang.strip():
            ctx['lang'] = lang.strip()
        return verification.with_context(ctx), None

    def _resolve(self, handler):
        payload = _body()
        env = env_for_api_key(payload=payload)
        if env is None:
            return _json({'status': 'error', 'error': 'api_key_required'}, 401)
        verification_id = payload.get('verification_id')
        verification, error = self._owned(env, verification_id)
        if error:
            return _json({'success': False, 'error': error})
        out = handler(env, verification, verification_id, payload)
        if not isinstance(out, dict):
            return _json(out)
        return _json(self._settle(env, verification_id, payload, out))

    def _settle(self, env, verification_id, payload, out):
        """What the phone shows once a plan is resolved, and what the thread keeps."""
        # A script already showed every field. The engine's long card would
        # say the reference again, and it is not the filled card. The thread
        # keeps that card, the one line, and the link.
        draft = _draft_for_plan(env, verification_id)
        if draft and out.get('success') is not False:
            session = _session_for(env, payload)
            outcome = 'cancelled' if out.get('status') == 'cancelled' else 'done'
            record = None
            if outcome == 'done':
                record = _record_for_draft(env, draft, out.get('records'))
            trace = _finish_draft(
                env, draft, session, outcome, record=record,
            )
            if trace:
                out = dict(out)
                out['trace'] = trace
                out['session_id'] = session.id
                return out
        ack = out.get('user_ack_message')
        if isinstance(ack, str) and ack.strip():
            rec = env['secretary.session'].get_or_create_for(
                env.user, session_id=payload.get('session_id'),
            )
            if rec:
                _keep_what_was_written(rec, out.get('records'))
                spoken = speakable_text(ack)
                # The card of what was written goes through the same screen as a
                # reply, or the phone shows the markdown raw. What the screen
                # drops is not painted: the ack carries record values.
                painted = screen_html(ack.strip())
                if painted:
                    rec.append_assistant(painted, speak=spoken)
                out = dict(out)
                out['ack_html'] = painted
                out['reply_speak'] = spoken
                out['session_id'] = rec.id
        return out

    @http.route(
        '/secretary/verification/pending', type='http', auth='none', readonly=False,
        methods=['GET', 'POST'], csrf=False, cors='*',
    )
    def pending(self, **kw):
        is_post = request.httprequest.method == 'POST'
        payload = _body() if is_post else {}
        env = env_for_api_key(payload=payload)
        if env is None:
            return _json({'status': 'error', 'error': 'api_key_required'}, 401)
        return _json({'status': 'ok', 'items': _pending_for_phone(env)})

    @http.route(
        '/secretary/accreditation', type='http', auth='none', readonly=False,
        methods=['POST'], csrf=False,
    )
    def accreditation(self, **kw):
        """Whether this phone may accept yet. The padlock asks when it is tapped and when the app comes back."""
        payload = _body()
        env = env_for_api_key(payload=payload)
        if env is None:
            return _json({'status': 'error', 'error': 'api_key_required'}, 401)
        return _json({'status': 'ok', 'accreditation': _accreditation(env, payload)})

    @http.route(
        '/secretary/verification/confirm', type='http', auth='none', readonly=False,
        methods=['POST'], csrf=False,
    )
    def confirm(self, **kw):
        return self._resolve(self._do_confirm)

    def _do_confirm(self, env, verification, verification_id, payload=None):
        """Accept, with this phone's accreditation. The walkie key alone accepts nothing.

        An MCP client holds the walkie key too; it does not hold the
        phone's secret, and it cannot accredit one. The engine does the
        same confirm as the Authorizations button and notes the accreditation.
        """
        grant = _accredited(env, payload)
        if not grant:
            return {
                'success': False,
                'error': 'not_accredited',
                'verification_id': verification_id,
                'accreditation': _accreditation(env, payload),
            }
        out = grant._accept(verification)
        if isinstance(out, dict) and out.get('success') is not False:
            _log_door(
                env,
                user_id=env.uid,
                endpoint='secretary_confirm',
                summary='Plan accepted with accreditation %s: %s' % (
                    grant.id, verification_id,
                ),
            )
        return out

    @http.route(
        '/secretary/verification/cancel', type='http', auth='none', readonly=False,
        methods=['POST'], csrf=False,
    )
    def cancel(self, **kw):
        return self._resolve(self._do_cancel)

    def _do_cancel(self, env, verification, verification_id, payload=None):
        from odoo.addons.pns_ai_mcp.controllers.safe_plan import (
            attach_verification_chat_hints,
        )
        data = verification.get_operation_data() or {}
        title = data.get('title') or ''
        steps = data.get('plan_steps') or []
        if verification.status == 'cancelled':
            return attach_verification_chat_hints(
                {
                    'success': True,
                    'status': 'cancelled',
                    'idempotent': True,
                    'verification_id': verification_id,
                },
                title, action='cancel', steps=steps, env=env,
            )
        if verification.executed or verification.status != 'pending':
            return {
                'success': False,
                'error': 'not_pending',
                'status': verification.status,
                'verification_id': verification_id,
            }
        try:
            verification.cancel_by_user(cancelled_uid=env.uid)
        except Exception as exc:
            _logger.exception('Secretary: cancel failed for %s', verification_id)
            return {'success': False, 'error': str(exc)}
        return attach_verification_chat_hints(
            {
                'success': True,
                'status': 'cancelled',
                'verification_id': verification_id,
            },
            title, action='cancel', steps=steps, env=env,
        )
