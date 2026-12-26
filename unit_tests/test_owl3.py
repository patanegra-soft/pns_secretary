# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""Odoo 20: the owl3 stack and the Python that reads the same on 14 to 20."""
import ast
import filecmp
import re
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[1]
_COMMON = _ROOT / 'common'
_OWL2 = _ROOT / 'stacks' / 'owl2' / 'pns_secretary'
_OWL3 = _ROOT / 'stacks' / 'owl3' / 'pns_secretary'


def _manifest(stack):
    path = _ROOT / 'stacks' / stack / 'pns_secretary' / '__manifest__.py'
    return ast.literal_eval(path.read_text(encoding='utf-8'))


def _differences(cmp, where=''):
    out = [where + name for name in cmp.diff_files + cmp.left_only + cmp.right_only]
    for name, sub in cmp.subdirs.items():
        if where + name == 'static/src':
            continue
        out += _differences(sub, where + name + '/')
    return out


def test_owl3_is_owl2_outside_static_src():
    assert _manifest('owl1')['version'] == _manifest('owl2')['version'] == _manifest('owl3')['version']
    assert _manifest('owl2') == _manifest('owl3')
    same = filecmp.dircmp(_OWL2, _OWL3, ignore=['__pycache__'])
    assert _differences(same) == []
    srcs = sorted(p.relative_to(_OWL2 / 'static' / 'src') for p in (_OWL2 / 'static' / 'src').rglob('*') if p.is_file())
    ported = sorted(p.relative_to(_OWL3 / 'static' / 'src') for p in (_OWL3 / 'static' / 'src').rglob('*') if p.is_file())
    assert srcs == ported


def test_owl3_screen_is_native_owl3():
    for path in (_OWL3 / 'static' / 'src').rglob('*'):
        if path.suffix not in ('.js', '.xml'):
            continue
        src = path.read_text(encoding='utf-8')
        assert 'static props' not in src, path.name
        assert 'pnsPatch' not in src, path.name
        assert 't-esc' not in src, path.name
        assert 'owl="1"' not in src, path.name
        assert not re.search(r'\bthis\.el\b', src), path.name
    src = (_OWL3 / 'static' / 'src' / 'js' / 'pdf_progress.js').read_text(encoding='utf-8')
    assert 'props = useProps(standardFieldProps);' in src
    # The copy field takes its props from pns_base's PnsCopyField (owl3 copy).
    src = (_OWL3 / 'static' / 'src' / 'js' / 'copy_char_widget.js').read_text(encoding='utf-8')
    assert 'extends PnsCopyField' in src
    drop = (_OWL3 / 'static' / 'src' / 'xml' / 'file_drop.xml').read_text(encoding='utf-8')
    # Odoo 20's Many2ManyBinaryField has no o_attachments div to slot into.
    assert 'o_attachments' not in drop
    assert 't-inherit' not in drop
    assert '<t t-call="web.Many2ManyBinaryField"/>' in drop
    js = (_OWL3 / 'static' / 'src' / 'js' / 'file_drop.js').read_text(encoding='utf-8')
    assert 'ev.currentTarget.parentElement.querySelector("input.o_input_file")' in js


def test_publish_conf_names_odoo_20():
    path = _ROOT / 'publish.conf'
    if not path.is_file():
        pytest.skip('publish.conf is not published')
    conf = path.read_text(encoding='utf-8')
    assert re.search(r'^owl3=20\.0$', conf, re.M)


def test_no_access_check_odoo_20_removed():
    for path in _COMMON.rglob('*.py'):
        src = path.read_text(encoding='utf-8')
        assert 'check_access_rights' not in src, path
        assert 'check_access_rule' not in src, path
        assert not re.search(r"['\"]datas['\"]|\.datas\b", src), path


def test_binary_fields_are_read_the_same_on_14_to_20():
    """Odoo 20 reads a Binary as a BinaryValue over the bytes, not base64."""
    ctrl = (_COMMON / 'controllers' / 'secretary.py').read_text(encoding='utf-8')
    image = ctrl.split('def _image_bytes(')[1].split('\ndef ')[0].split('\nclass ')[0]
    assert 'data = binary_bytes(raw)' in image
    settings = (_COMMON / 'models' / 'res_config_settings.py').read_text(encoding='utf-8')
    icon = settings.split('def _secretary_icon_b64(')[1].split('\n    def ')[0]
    assert 'binary_bytes(icon)' in icon
    assert '.strip()' not in icon
    tools = (_COMMON / 'models' / 'secretary_script_tools.py').read_text(encoding='utf-8')
    assert 'binary_bytes(self.json_file)' in tools
    assert 'b64decode(self.json_file)' not in tools


def test_unique_keys_survive_odoo_20():
    """Odoo 20 only logs ``_sql_constraints``: the unique key would be gone."""
    for path in (_COMMON / 'models').glob('*.py'):
        src = path.read_text(encoding='utf-8')
        if '_sql_constraints' not in src:
            continue
        assert 'if ODOO_VERSION >= 19:' in src, path.name
        assert 'models.Constraint(' in src, path.name
        assert src.count('models.Constraint(') == len(re.findall(r"^\s+\(?\s*'\w+_uniq'", src, re.M)), path.name
