# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2025-2026 Patanegra Soft <https://patanegra.com>
"""PWA brand: name, icon bytes, asset version. Config is the source of truth."""

import base64
import hashlib
import logging
import os
import struct
import zlib

from .base_host import host_from_base_url
from .secretary_identity import SECRETARY_AGENT_CODE

_logger = logging.getLogger(__name__)

DEFAULT_PWA_NAME = 'PNS Secretary'
ICP_PWA_NAME = 'pns_secretary.pwa_name'
ICP_PWA_ICON = 'pns_secretary.pwa_icon'
ICP_PWA_ASSET_VERSION = 'pns_secretary.pwa_asset_version'

#: The walkie page. A change here renames the phone cache. An Odoo
#: screen (a grid, a menu) does not, so it does not alarm the user.
_SHELL_FILES = (
    'static/src/app/index.html',
    'static/src/app/css/app.css',
    'static/src/app/js/app.js',
    'static/src/app/js/fab-menu-layout.js',
    'static/src/app/sw.js',
    'static/src/app/odoo.png',
)


def _module_static(*parts):
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(here, 'static', *parts)


def default_icon_path(size):
    if size == 512:
        return _module_static('src', 'app', 'icons', 'icon-512.png')
    return _module_static('src', 'app', 'icons', 'icon-192.png')


def _solid_png(size, rgb=(135, 90, 123)):
    """Minimal PNG so the icon route never 404s. Chrome refuses a missing icon."""
    width = height = max(int(size or 192), 48)
    red, green, blue = rgb
    raw = b''.join(
        b'\x00' + bytes((red, green, blue)) * width for _ in range(height)
    )

    def chunk(tag, data):
        crc = zlib.crc32(tag + data) & 0xffffffff
        return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', crc)

    return (
        b'\x89PNG\r\n\x1a\n'
        + chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0))
        + chunk(b'IDAT', zlib.compress(raw, 9))
        + chunk(b'IEND', b'')
    )


def read_default_icon(size=192):
    path = default_icon_path(size)
    try:
        with open(path, 'rb') as handle:
            data = handle.read()
    except IOError:
        _logger.warning('Secretary default icon missing: %s', path)
        return _solid_png(size)
    if data.startswith(b'\x89PNG'):
        return data
    return _solid_png(size)


def pwa_one_line(name):
    """Installer, title and home-screen label. One line, not sliced.

    'Secretaria OCC' stays whole. The OS may wrap the home-screen label.
    """
    return ' '.join((name or '').split()) or DEFAULT_PWA_NAME


def looks_like_svg(raw):
    """True when ``raw`` is SVG (PWA icons must be raster PNG)."""
    if not raw:
        return False
    if raw.startswith(b'\xef\xbb\xbf'):
        raw = raw[3:]
    head = raw.lstrip().lower()
    if head.startswith(b'<svg'):
        return True
    return head.startswith(b'<?xml') and b'<svg' in head[:2048]


def _rasterize_png(raw, size):
    try:
        from odoo.tools.image import image_process
    except ImportError:
        return b''
    payload = base64.b64encode(raw)
    attempts = (
        {'size': (size, size), 'crop': True, 'output_format': 'PNG'},
        {'size': (size, size), 'crop': True},
        {'size': (size, size)},
    )
    for kwargs in attempts:
        try:
            out = image_process(payload, **kwargs)
            if out:
                return base64.b64decode(out)
        except TypeError:
            continue
        except Exception:
            _logger.warning(
                'Secretary PWA icon could not be rasterized; using default',
                exc_info=True,
            )
            return b''
    return b''


def read_branding(env):
    ICP = env['ir.config_parameter'].sudo()
    name = (ICP.get_param(ICP_PWA_NAME) or '').strip() or DEFAULT_PWA_NAME
    icon_b64 = (ICP.get_param(ICP_PWA_ICON) or '').strip()
    try:
        version = int(ICP.get_param(ICP_PWA_ASSET_VERSION) or 1)
    except (TypeError, ValueError):
        version = 1
    if version < 1:
        version = 1
    host = host_from_base_url(ICP.get_param('web.base.url') or '')
    return {
        'name': name,
        'short_name': pwa_one_line(name),
        'icon_b64': icon_b64,
        'version': version,
        'host': host,
        'module_version': installed_module_version(env),
    }


def shell_fingerprint():
    """Short hash of the walkie files. Same bytes, same name, on every host."""
    digest = hashlib.sha256()
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for rel in _SHELL_FILES:
        digest.update(rel.encode('utf-8'))
        path = os.path.join(root, *rel.split('/'))
        try:
            with open(path, 'rb') as handle:
                digest.update(handle.read())
        except IOError:
            digest.update(b'-')
    return digest.hexdigest()[:16]


def pwa_cache_token(brand):
    """Name of the phone cache.

    The Odoo module version is not in it. A grid change must not tell
    the walkie there is a new app. The shell files and the icon counter
    are. The APK is a different check (its own versionCode).
    """
    return '%s.%s' % (shell_fingerprint(), brand.get('version') or 1)


def installed_module_version(env):
    """What this instance has after install or ``-u``. Empty if unknown."""
    if env is None:
        return ''
    try:
        row = env['ir.module.module'].sudo().search(
            [('name', '=', SECRETARY_AGENT_CODE)], limit=1,
        )
    except Exception:
        _logger.warning(
            'Secretary: could not read ir.module.module version',
            exc_info=True,
        )
        return ''
    if not row:
        return ''
    raw = row.installed_version or getattr(row, 'latest_version', None) or ''
    return str(raw).strip()


def icon_bytes(env, size=192):
    brand = read_branding(env)
    raw_b64 = brand.get('icon_b64') or ''
    if raw_b64:
        try:
            raw = base64.b64decode(raw_b64)
        except (TypeError, ValueError):
            _logger.warning('Secretary PWA icon is not valid base64; using default')
            raw = b''
        if raw and not looks_like_svg(raw):
            png = _rasterize_png(raw, size)
            if png:
                return png
            if raw.startswith(b'\x89PNG'):
                return raw
    return read_default_icon(size) or _solid_png(size)


def bump_asset_version(env):
    ICP = env['ir.config_parameter'].sudo()
    brand = read_branding(env)
    nxt = brand['version'] + 1
    ICP.set_param(ICP_PWA_ASSET_VERSION, str(nxt))
    return nxt
