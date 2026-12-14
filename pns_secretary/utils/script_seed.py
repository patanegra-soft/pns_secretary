# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""The walkie's scripts, as they sit on disk.

Restore reads this file. It does not ask models for a hook that used
to invent FAB fields, and it does not keep a second copy of the
fields in Python. The XML is the seed: what the phone asks is here.
"""
import ast
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET

SEED_REL = ('data', 'secretary_script_seed.xml')


def seed_path(root=None):
    """The data file this module ships. ``root`` is the addon root."""
    if root is None:
        root = Path(__file__).resolve().parents[1]
    return Path(root).joinpath(*SEED_REL)


def read_seed(path=None):
    """Kinds, templates and lines as plain dicts, in file order.

    Secretary ships no script file of its own. A missing file is an empty
    seed, not an error: the kinds live in the module that owns the records.
    """
    path = Path(path) if path else seed_path()
    if not path.is_file():
        return {'kinds': [], 'templates': [], 'lines': []}
    tree = ET.parse(str(path))
    kinds = []
    templates = []
    lines = []
    kind_key = {}
    template_key = {}
    for row in tree.getroot().findall('record'):
        model = row.get('model')
        xmlid = row.get('id')
        fields = _fields(row)
        if model == 'secretary.draft.kind':
            key = fields.get('key') or ''
            kind_key[xmlid] = key
            kinds.append({'xmlid': xmlid, 'key': key, 'values': fields})
        elif model == 'secretary.script.template':
            key = fields.get('key') or ''
            template_key[xmlid] = key
            kind_ref = fields.pop('kind_id', None)
            templates.append({
                'xmlid': xmlid,
                'key': key,
                'kind_xmlid': kind_ref,
                'kind_key': kind_key.get(kind_ref, ''),
                'values': fields,
            })
        elif model == 'secretary.script.template.line':
            tpl_ref = fields.pop('template_id', None)
            lines.append({
                'xmlid': xmlid,
                'template_xmlid': tpl_ref,
                'template_key': template_key.get(tpl_ref, ''),
                'values': fields,
            })
    return {'kinds': kinds, 'templates': templates, 'lines': lines}


def lines_of(data, template_key):
    return [line for line in data['lines'] if line['template_key'] == template_key]


def fingerprint(template, lines):
    """A short stamp of one script as the file writes it."""
    values = dict(template.get('values') or {})
    raw = json.dumps(
        {
            'values': values,
            'lines': [line.get('values') or {} for line in lines],
        },
        sort_keys=True, ensure_ascii=False, default=str,
    )
    return hashlib.sha256(raw.encode('utf-8')).hexdigest()[:32]


def _fields(row):
    out = {}
    for field in row.findall('field'):
        name = field.get('name')
        if not name:
            continue
        if field.get('eval') is not None:
            out[name] = ast.literal_eval(field.get('eval'))
        elif field.get('ref'):
            out[name] = field.get('ref')
        else:
            out[name] = (field.text or '').strip()
    return out
