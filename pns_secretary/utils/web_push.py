# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2025-2026 Patanegra Soft <https://patanegra.com>
"""VAPID + Web Push for the walkie. Skip quietly when crypto is missing."""

import base64
import json
import logging
import os
import struct
import time

_logger = logging.getLogger(__name__)

ICP_VAPID_PRIVATE = 'pns_secretary.vapid_private'
ICP_VAPID_PUBLIC = 'pns_secretary.vapid_public'
_VAPID_SUB_FALLBACK = 'https://patanegra.com'


def _b64url(raw):
    return base64.urlsafe_b64encode(raw).rstrip(b'=').decode('ascii')


def _b64url_decode(text):
    pad = '=' * ((4 - len(text) % 4) % 4)
    return base64.urlsafe_b64decode((text + pad).encode('ascii'))


def _vapid_sub(env=None):
    """Contact URI for the VAPID JWT. FCM rejects mailto:localhost."""
    email = ''
    website = ''
    if env is not None:
        try:
            company = env.company.sudo()
            email = (company.email or '').strip()
            website = (company.website or '').strip()
        except Exception:
            email = ''
            website = ''
    if email and '@' in email:
        return 'mailto:%s' % email
    if website.startswith('http://') or website.startswith('https://'):
        return website.rstrip('/')
    return _VAPID_SUB_FALLBACK


def vapid_public(env):
    """Uncompressed P-256 public key (urlsafe). Empty if keys cannot be made."""
    keys = _ensure_vapid(env)
    return keys.get('public') or ''


def _ensure_vapid(env):
    ICP = env['ir.config_parameter'].sudo()
    priv = (ICP.get_param(ICP_VAPID_PRIVATE) or '').strip()
    pub = (ICP.get_param(ICP_VAPID_PUBLIC) or '').strip()
    if priv and pub:
        return {'private': priv, 'public': pub}
    made = _generate_vapid()
    if not made:
        return {}
    ICP.set_param(ICP_VAPID_PRIVATE, made['private'])
    ICP.set_param(ICP_VAPID_PUBLIC, made['public'])
    return made


def _generate_vapid():
    try:
        from cryptography.hazmat.primitives.asymmetric import ec
        from cryptography.hazmat.primitives.serialization import (
            Encoding,
            PublicFormat,
        )
    except ImportError:
        _logger.warning('Secretary: cryptography missing; no Web Push keys')
        return {}
    key = ec.generate_private_key(ec.SECP256R1())
    priv = key.private_numbers().private_value.to_bytes(32, 'big')
    pub = key.public_key().public_bytes(
        Encoding.X962, PublicFormat.UncompressedPoint,
    )
    return {'private': _b64url(priv), 'public': _b64url(pub)}


def endpoint_refused(endpoint):
    """Why Odoo will not post to this push address, or '' when it may.

    The address comes from the phone. A push service is a public https
    host; anything else is the server being asked to call inside its own
    network.
    """
    url = (endpoint or '').strip()
    if not url.lower().startswith('https://'):
        return 'A push endpoint must be https.'
    from odoo.addons.pns_ai_mcp.utils.fetch_url_safe import non_public_host_error
    return non_public_host_error(url)


def send_web_push(env, endpoint, p256dh, auth, payload):
    """POST one notification. True when the push service accepted it."""
    keys = _ensure_vapid(env)
    if not keys or not endpoint or not p256dh or not auth:
        return False
    refused = endpoint_refused(endpoint)
    if refused:
        _logger.warning('Secretary: push endpoint refused: %s', refused)
        return False
    body = json.dumps(payload, ensure_ascii=False).encode('utf-8')
    return _send_with_cryptography(
        keys, endpoint, p256dh, auth, body, _vapid_sub(env),
    )


def _send_with_cryptography(keys, endpoint, p256dh, auth, body, vapid_sub=None):
    try:
        from cryptography.hazmat.primitives.asymmetric import ec
        from cryptography.hazmat.primitives import hashes
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        from cryptography.hazmat.primitives.kdf.hkdf import HKDF
        from cryptography.hazmat.primitives.serialization import (
            Encoding,
            PublicFormat,
        )
        from odoo.addons.pns_ai_mcp.utils.fetch_url_safe import request_public_http
    except ImportError:
        _logger.warning('Secretary: cannot send Web Push without cryptography')
        return False
    user_pub = _b64url_decode(p256dh)
    auth_secret = _b64url_decode(auth)
    eph = ec.generate_private_key(ec.SECP256R1())
    eph_pub = eph.public_key().public_bytes(
        Encoding.X962, PublicFormat.UncompressedPoint,
    )
    peer = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), user_pub)
    shared = eph.exchange(ec.ECDH(), peer)
    ikm = HKDF(
        algorithm=hashes.SHA256(),
        length=32,
        salt=auth_secret,
        info=b'WebPush: info\x00' + user_pub + eph_pub,
    ).derive(shared)
    salt = os.urandom(16)
    key_prk = HKDF(
        algorithm=hashes.SHA256(),
        length=16,
        salt=salt,
        info=b'Content-Encoding: aes128gcm\x00',
    ).derive(ikm)
    nonce = HKDF(
        algorithm=hashes.SHA256(),
        length=12,
        salt=salt,
        info=b'Content-Encoding: nonce\x00',
    ).derive(ikm)
    record = body + b'\x02'
    ciphertext = AESGCM(key_prk).encrypt(nonce, record, None)
    rs = 4096
    header = salt + struct.pack('!L', rs) + bytes([len(eph_pub)]) + eph_pub
    packed = header + ciphertext
    vapid = _vapid_header(keys, endpoint, vapid_sub or _VAPID_SUB_FALLBACK)
    if not vapid:
        return False
    try:
        # A push service answers where it was asked. A redirect is not
        # followed, and every hop is checked to be on the public internet.
        resp = request_public_http(
            'POST',
            endpoint,
            data=packed,
            headers={
                'TTL': '120',
                'Urgency': 'high',
                'Content-Type': 'application/octet-stream',
                'Content-Encoding': 'aes128gcm',
                'Authorization': vapid,
            },
            timeout=15,
            max_redirects=0,
        )
    except Exception:
        _logger.warning('Secretary: push endpoint unreachable', exc_info=True)
        return False
    if resp.status_code in (200, 201, 202):
        return True
    if resp.status_code in (404, 410):
        raise PushGone()
    _logger.warning(
        'Secretary: push service %s: %s', resp.status_code, resp.text[:200],
    )
    return False


class PushGone(Exception):
    """Subscription is dead. Caller should unlink it."""


def _vapid_header(keys, endpoint, vapid_sub=None):
    try:
        from cryptography.hazmat.primitives.asymmetric import ec
        from cryptography.hazmat.primitives import hashes
        from cryptography.hazmat.primitives.asymmetric.utils import (
            decode_dss_signature,
        )
        from urllib.parse import urlparse
    except ImportError:
        return ''
    parsed = urlparse(endpoint)
    aud = '%s://%s' % (parsed.scheme, parsed.netloc)
    header = _b64url(json.dumps(
        {'typ': 'JWT', 'alg': 'ES256'}, separators=(',', ':'),
    ).encode('utf-8'))
    claims = _b64url(json.dumps(
        {
            'aud': aud,
            'exp': int(time.time()) + 12 * 3600,
            'sub': vapid_sub or _VAPID_SUB_FALLBACK,
        },
        separators=(',', ':'),
    ).encode('utf-8'))
    signing = ('%s.%s' % (header, claims)).encode('ascii')
    priv = int.from_bytes(_b64url_decode(keys['private']), 'big')
    key = ec.derive_private_key(priv, ec.SECP256R1())
    der = key.sign(signing, ec.ECDSA(hashes.SHA256()))
    r_int, s_int = decode_dss_signature(der)
    sig = _b64url(r_int.to_bytes(32, 'big') + s_int.to_bytes(32, 'big'))
    jwt = '%s.%s.%s' % (header, claims, sig)
    return 'vapid t=%s, k=%s' % (jwt, keys['public'])
