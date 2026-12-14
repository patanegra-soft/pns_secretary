# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""The Odoo origin written into the APK on the way out.

The APK Signing Block sits between the last zip entry and the central
directory. The v2/v3 signatures cover the entries, the central directory and
the end record, and only their own pairs inside the block. A pair with another
id is carried and not checked, so the server can add one per download and the
signature still verifies. The app reads its own file on first run and starts
on this Odoo with no address to type.
"""

import struct

ORIGIN_ID = 0x504E5331
_MAGIC = b'APK Sig Block 42'
_PADDING_ID = 0x42726577
_EOCD = b'PK\x05\x06'
_PAGE = 4096


def _signing_block(data):
    """(block start, central directory offset, end record offset), or None."""
    at = data.rfind(_EOCD, max(0, len(data) - 65557))
    if at < 0 or at + 22 > len(data):
        return None
    cd_offset = struct.unpack_from('<I', data, at + 16)[0]
    if cd_offset < 32 or cd_offset > at:
        return None
    if data[cd_offset - 16:cd_offset] != _MAGIC:
        return None
    size = struct.unpack_from('<Q', data, cd_offset - 24)[0]
    start = cd_offset - size - 8
    if start < 0 or struct.unpack_from('<Q', data, start)[0] != size:
        return None
    return start, cd_offset, at


def _pairs(data, start, cd_offset):
    out = []
    at = start + 8
    end = cd_offset - 24
    while at + 12 <= end:
        length = struct.unpack_from('<Q', data, at)[0]
        if length < 4 or at + 8 + length > end:
            return None
        pair_id = struct.unpack_from('<I', data, at + 8)[0]
        out.append((pair_id, data[at + 12:at + 8 + length]))
        at += 8 + length
    return out


def _pack(pair_id, value):
    return struct.pack('<QI', len(value) + 4, pair_id) + value


def stamp_origin(data, origin):
    """The same APK with this origin in its signing block. Unchanged if it cannot."""
    origin = (origin or '').strip()
    found = _signing_block(data) if origin else None
    if not found:
        return data
    start, cd_offset, eocd = found
    pairs = _pairs(data, start, cd_offset)
    if pairs is None:
        return data
    body = b''.join(
        _pack(pair_id, value) for pair_id, value in pairs
        if pair_id not in (ORIGIN_ID, _PADDING_ID)
    )
    body += _pack(ORIGIN_ID, origin.encode('utf-8'))
    total = 8 + len(body) + 8 + 16
    pad = (-total) % _PAGE
    if pad and pad < 12:
        pad += _PAGE
    if pad:
        body += _pack(_PADDING_ID, b'\0' * (pad - 12))
    size = len(body) + 8 + 16
    block = struct.pack('<Q', size) + body + struct.pack('<Q', size) + _MAGIC
    shift = len(block) - (cd_offset - start)
    tail = bytearray(data[cd_offset:])
    struct.pack_into('<I', tail, eocd - cd_offset + 16, cd_offset + shift)
    return data[:start] + block + bytes(tail)
