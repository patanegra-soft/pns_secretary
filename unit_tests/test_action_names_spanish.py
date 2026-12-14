# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""A server action's Spanish name is the msgid of its own English name.

A reference stuck on the wrong entry renamed Export and Import to
"Crear factura" in the list's Action menu.
"""
import re
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_POS = (
    _ROOT / 'stacks' / 'owl1' / 'pns_secretary' / 'i18n' / 'es.po',
    _ROOT / 'stacks' / 'owl2' / 'pns_secretary' / 'i18n' / 'es.po',
)


def _actions():
    out = {}
    for xml in sorted((_ROOT / 'common').rglob('*.xml')):
        text = xml.read_text(encoding='utf-8')
        for xid, body in re.findall(
            r'<record id="([^"]+)" model="ir\.actions\.server">(.*?)</record>', text, re.S,
        ):
            name = re.search(r'<field name="name">([^<]+)</field>', body)
            if name:
                out[xid] = name.group(1)
    return out


def _entries(text):
    """Each msgid with every reference above it, as gettext reads them."""
    refs = []
    for line in text.splitlines():
        if line.startswith('#: '):
            refs.extend(line[3:].split())
        elif line.startswith('msgid "'):
            yield refs, line[len('msgid "'):-1]
            refs = []


def test_each_action_reference_sits_on_its_own_name():
    actions = _actions()
    for po in _POS:
        text = po.read_text(encoding='utf-8')
        for refs, msgid in _entries(text):
            for ref in refs:
                prefix = 'model:ir.actions.server,name:pns_secretary.'
                if ref.startswith(prefix):
                    xid = ref[len(prefix):]
                    assert actions.get(xid, msgid) == msgid, (po.name, xid, msgid)
