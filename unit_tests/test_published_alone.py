# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""Secretary installed alone, as GitHub ships it: no scripts nobody wrote, no app nobody built."""
import ast
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[1]
_STACKS = ('owl1', 'owl2', 'owl3')


def _manifest(stack):
    path = _ROOT / 'stacks' / stack / 'pns_secretary' / '__manifest__.py'
    return ast.literal_eval(path.read_text(encoding='utf-8'))


def _shipped_data(stack):
    for rel in _manifest(stack)['data']:
        own = _ROOT / 'stacks' / stack / 'pns_secretary' / rel
        path = own if own.exists() else _ROOT / 'common' / rel
        yield path.read_text(encoding='utf-8')


def test_secretary_seeds_no_script():
    """Notice and Opportunity come from whoever seeds them. Alone, the FAB has none."""
    for stack in _STACKS:
        for text in _shipped_data(stack):
            assert 'model="secretary.draft.kind"' not in text
            assert 'model="secretary.script.template"' not in text
    for path in (_ROOT / 'common').rglob('*.py'):
        assert 'def secretary_draft_kinds(' not in path.read_text(encoding='utf-8'), path


def test_the_phone_gets_only_the_kinds_that_exist():
    kind = (_ROOT / 'common' / 'models' / 'secretary_draft_kind.py').read_text(encoding='utf-8')
    offered = kind.split('    def offered_to(')[1].split('\n    def ')[0]
    assert 'self.sudo().with_context(lang=lang).search([])' in offered
    door = (_ROOT / 'common' / 'controllers' / 'secretary.py').read_text(encoding='utf-8')
    assert "payload['drafts'] = env['secretary.draft.kind'].offered_to(env.user)" in door
    assert "payload['drafts'] = []" in door


def test_settings_offer_the_app_only_when_its_apk_is_here():
    settings = (_ROOT / 'common' / 'models' / 'res_config_settings.py').read_text(encoding='utf-8')
    shipped = settings.split('    def _secretary_app_shipped(')[1].split('\n    def ')[0]
    assert "self.env['secretary.phone']._secretary_apks()" in shipped
    assert 'os.path.isfile(' in shipped
    for stack in _STACKS:
        view = (
            _ROOT / 'stacks' / stack / 'pns_secretary' / 'views'
            / 'res_config_settings_mcp_agents_views.xml'
        ).read_text(encoding='utf-8')
        block = view.split("attrs=\"{'invisible': [('secretary_app_shipped', '=', False)]}\"")[1]
        block = block.split('In a browser')[0]
        assert 'name="secretary_app_url"' in block
        assert 'name="secretary_app_base"' in block


def test_the_android_shell_stays_home():
    exclude = _ROOT / 'publish.exclude'
    if not exclude.exists():
        pytest.skip('publish.exclude is not published either')
    rules = exclude.read_text(encoding='utf-8').splitlines()
    assert '/android/' in rules
    assert '*.apk' in rules
