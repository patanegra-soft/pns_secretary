# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""The versionCode baked into an APK. Not the Odoo module version."""

import struct
import zipfile


def _u16(data, at):
    return struct.unpack_from('<H', data, at)[0]


def _u32(data, at):
    return struct.unpack_from('<I', data, at)[0]


def _pool_strings(data, at):
    """UTF-16 string pool. Empty when the chunk is not one."""
    if at + 28 > len(data) or _u16(data, at) != 0x0001:
        return []
    count = _u32(data, at + 8)
    flags = _u32(data, at + 16)
    start = at + _u32(data, at + 20)
    if flags & (1 << 8):
        return []
    out = []
    for index in range(count):
        off = start + _u32(data, at + 28 + index * 4)
        if off + 2 > len(data):
            out.append('')
            continue
        nchars = _u16(data, off)
        chars = data[off + 2:off + 2 + nchars * 2]
        out.append(chars.decode('utf-16le', 'replace'))
    return out


def _manifest_attr(xml, name):
    """One attribute of the manifest element, or None."""
    if len(xml) < 8 or _u16(xml, 0) != 0x0003:
        return None
    strings = _pool_strings(xml, 8)
    if not strings:
        return None
    try:
        wanted = strings.index(name)
    except ValueError:
        return None
    at = 8
    end = min(len(xml), _u32(xml, 4) or len(xml))
    while at + 8 <= end:
        kind = _u16(xml, at)
        size = _u32(xml, at + 4)
        if size < 8 or at + size > len(xml):
            break
        if kind == 0x0102:
            header = _u16(xml, at + 2)
            count = _u16(xml, at + 28)
            attr_size = _u16(xml, at + 26) or 20
            base = at + header
            for nth in range(count):
                pos = base + nth * attr_size
                if pos + 20 > len(xml):
                    break
                attr = _u32(xml, pos + 4)
                data_type = xml[pos + 15]
                data = _u32(xml, pos + 16)
                if attr != wanted:
                    continue
                if data_type == 0x03 and data < len(strings):
                    return strings[data]
                if data_type in (0x10, 0x11):
                    return int(data)
        at += size
    return None


def version_code_from_apk(path):
    """Integer versionCode from AndroidManifest.xml, or 0 when it is not there."""
    try:
        with zipfile.ZipFile(path) as bundle:
            xml = bundle.read('AndroidManifest.xml')
    except Exception:
        return 0
    found = _manifest_attr(xml, 'versionCode')
    return int(found) if isinstance(found, int) else 0


def version_name_from_apk(path):
    """versionName from AndroidManifest.xml, such as 0.1.24. Empty if absent."""
    try:
        with zipfile.ZipFile(path) as bundle:
            xml = bundle.read('AndroidManifest.xml')
    except Exception:
        return ''
    found = _manifest_attr(xml, 'versionName')
    return found if isinstance(found, str) else ''
