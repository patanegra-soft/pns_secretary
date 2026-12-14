# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
import re
import importlib.util
from pathlib import Path
import sys

from _pack import engine_file

_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT / 'common'))

from utils.secretary_identity import (  # noqa: E402
    ICP_IDENTITY,
    MODULE_NAME,
    SECRETARY_AGENT_CODE,
    display_product_name,
    read_identity_name,
    secretary_host_identity_registry,
)

_PACK = (
    _ROOT / 'common' / 'ai' / 'contexts' / 'domain' / 'self_secretary'
    / 'self_secretary.xml'
)


def _settings():
    return (_ROOT / 'common' / 'models' / 'res_config_settings.py').read_text(
        encoding='utf-8',
    )


def _view(stack):
    return (
        _ROOT / 'stacks' / stack / 'pns_secretary' / 'views'
        / 'res_config_settings_mcp_agents_views.xml'
    ).read_text(encoding='utf-8')


def test_pwa_name_and_chat_identity_are_separate():
    assert ICP_IDENTITY == 'pns_secretary.identity'
    assert MODULE_NAME == 'Secretary'
    src = _settings()
    assert "'secretary_identity': read_identity_name" in src
    assert "'secretary_pwa_name': brand['name']" in src
    assert 'ICP.set_param(ICP_PWA_NAME' in src
    assert 'ICP.set_param(ICP_IDENTITY' in src
    assert 'DEFAULT_PWA_NAME' in src
    assert 'display_product_name' not in src
    brand = (_ROOT / 'common' / 'utils' / 'branding.py').read_text(
        encoding='utf-8',
    )
    assert "DEFAULT_PWA_NAME = 'PNS Secretary'" in brand
    assert 'display_product_name(env)' not in brand
    agent = (_ROOT / 'common' / 'models' / 'ai_agent.py').read_text(
        encoding='utf-8',
    )
    assert '_secretary_restore_brand_name' in agent
    assert 'MODULE_NAME' in agent
    assert "'is_agent_conversational': True" in agent


def test_empty_identity_is_the_module_name():
    assert read_identity_name(None) == ''
    assert display_product_name(None) == MODULE_NAME
    entry = secretary_host_identity_registry(None)[SECRETARY_AGENT_CODE]
    assert entry['product_name'] == MODULE_NAME
    assert entry['vendor'] == 'PATANEGRA Soft'


def test_configured_identity_is_the_product_name():
    class _ICP(object):
        def get_param(self, key):
            return 'Custom Walkie' if key == ICP_IDENTITY else ''

    class _Env(object):
        def __getitem__(self, _name):
            class _Model(object):
                def sudo(self):
                    return _ICP()
            return _Model()

    assert read_identity_name(_Env()) == 'Custom Walkie'
    assert display_product_name(_Env()) == 'Custom Walkie'
    entry = secretary_host_identity_registry(_Env())[SECRETARY_AGENT_CODE]
    assert entry['product_name'] == 'Custom Walkie'


def test_self_pack_is_tone_only_and_exclusive():
    text = _PACK.read_text(encoding='utf-8')
    assert '<code>self_secretary</code>' in text
    assert '<agent_codes>pns_secretary</agent_codes>' in text
    assert '<product_name>' not in text
    assert '<display_name>' not in text
    assert '<vendor>' not in text
    assert 'exactly as written' in text
    assert 'PNS Secretary' not in text
    assert 'not the PWA / home-screen' in text
    assert 'pns_ai_chatboo' not in text
    assert 'Off-topic requests' in text
    assert 'Still answer' in text
    assert 'playfully sarcastic' in text
    assert 'party budget' in text
    assert 'need **no**\nprotest' in text or 'need **no** protest' in text
    assert '## Figures and reports' in text
    assert 'report_outline' in text
    assert 'trigger phrases' in text


def test_settings_views_keep_identity_next_to_icon():
    for stack in ('owl1', 'owl2', 'owl3'):
        xml = _view(stack)
        assert 'secretary_pwa_icon' in xml
        assert 'secretary_identity' in xml
        assert 'secretary_pwa_name' in xml
        assert 'Chat identity' in xml
        assert 'Not the PWA name' in xml
        assert xml.index('secretary_pwa_name') < xml.index('secretary_pwa_icon')
        assert xml.index('secretary_pwa_icon') < xml.index('secretary_identity')


def test_seed_imports_and_pins_self_pack():
    data = (
        _ROOT / 'common' / 'data' / 'secretary_context_data.xml'
    ).read_text(encoding='utf-8')
    assert "_import_all_from_module" in data
    assert "'pns_secretary'" in data
    assert '_secretary_pin_self_pack' in data
    agent = (_ROOT / 'common' / 'data' / 'ai_agent_data.xml').read_text(
        encoding='utf-8',
    )
    assert 'self_secretary' in agent
    assert '@pns_secretary' in agent
    assert '@pns_business_area' in agent
    assert all(
        pack.startswith('pns_')
        for pack in re.findall(r"'@(\w+)'", agent)
    )
    assert 'is_agent_conversational' in agent
    stamp = (
        _ROOT / 'common' / 'data' / 'ai_agent_conversational.xml'
    ).read_text(encoding='utf-8')
    assert 'noupdate="1"' not in stamp
    assert 'ai_agent_secretary' in stamp
    assert 'eval="True"' in stamp
    versions = []
    for stack in ('owl1', 'owl2', 'owl3'):
        manifest = (
            _ROOT / 'stacks' / stack / 'pns_secretary' / '__manifest__.py'
        ).read_text(encoding='utf-8')
        assert 'secretary_context_data.xml' in manifest
        assert 'ai_agent_conversational.xml' in manifest
        versions.append(
            manifest.split("'version': '", 1)[1].split("'", 1)[0],
        )
    assert versions[0] == versions[1]
    assert versions[0].startswith('1.0.')


def test_engine_own_self_pack_code_is_self_secretary():
    spec = importlib.util.spec_from_file_location(
        'agent_identity', engine_file('common/utils/agent_identity.py'),
    )
    ident = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ident)
    assert ident.own_self_pack_code('pns_secretary') == 'self_secretary'
    assert ident.is_foreign_identity_pack('pns_ai_chatboo', 'self_secretary')
    assert not ident.is_retired_self_pack_code('self_secretary')


def test_the_pack_knows_the_names_arrive_spoken():
    """A mangled proper noun must become a question, not an empty field."""
    text = _PACK.read_text(encoding='utf-8')
    assert 'Dictated names' in text
    assert 'look for it by affinity' in text
    assert 'closest rows' in text
    assert 'Never carry on with the field empty' in text
    # The cure is structural: no list of words this locale happens to confuse.
    assert 'transcriber' in text
    assert 'ciudad' not in text.lower()
