# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""Every model name has Spanish. Odoo writes it in the chatter ("Billable ticket created")."""
import re
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]


def _models():
    out = []
    for py in sorted((_ROOT / 'common' / 'models').glob('*.py')):
        text = py.read_text(encoding='utf-8')
        for block in re.split(r'\nclass ', text)[1:]:
            name = re.search(r"_name = '([^']+)'", block)
            desc = re.search(r"_description = '([^']+)'", block)
            if name and desc:
                out.append((name.group(1), desc.group(1)))
    return out


def test_every_model_name_is_in_both_catalogs():
    models = _models()
    assert models
    for po in (
        _ROOT / 'stacks' / 'owl1' / 'pns_secretary' / 'i18n' / 'es.po',
        _ROOT / 'stacks' / 'owl2' / 'pns_secretary' / 'i18n' / 'es.po',
    ):
        text = po.read_text(encoding='utf-8')
        for name, desc in models:
            ref = 'model:ir.model,name:pns_secretary.model_%s\n' % name.replace('.', '_')
            assert ref in text, (po.name, name)
            assert 'msgid "%s"' % desc in text, (po.name, desc)
