# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""The walkie's link brings the PIN; the installed app spends it."""
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_APP = _ROOT / 'common' / 'static' / 'src' / 'app'
_JS = (_APP / 'js' / 'app.js').read_text(encoding='utf-8')
_HTML = (_APP / 'index.html').read_text(encoding='utf-8')
_DESK = (_ROOT / 'common' / 'models' / 'key_pin_link.py').read_text(encoding='utf-8')


def _fn(name):
    return _JS.split('function %s(' % name)[1].split('\n    function ')[0]


def test_secretary_brings_its_own_link_column():
    assert "_inherit = 'ai.mcp.user'" in _DESK
    assert "string='Secretary'" in _DESK
    assert "'%s/secretary/#pin=%s' % (base, pin)" in _DESK
    views = (_ROOT / 'common' / 'views' / 'ai_mcp_user_views.xml').read_text(encoding='utf-8')
    assert views.count('name="secretary_pin_link"') == 2
    for stack in ('owl1', 'owl2', 'owl3'):
        init = (_ROOT / 'stacks' / stack / 'pns_secretary' / 'models' / '__init__.py')
        assert 'from . import key_pin_link' in init.read_text(encoding='utf-8'), stack
        manifest = (_ROOT / 'stacks' / stack / 'pns_secretary' / '__manifest__.py')
        assert "'views/ai_mcp_user_views.xml'" in manifest.read_text(encoding='utf-8'), stack


def test_the_leftover_cleanup_spares_the_live_views():
    import re
    pin = (_ROOT / 'common' / 'models' / 'mcp_user_pin.py').read_text(encoding='utf-8')
    dropped = set(re.findall(r"'pns_secretary\.(\w+)'", pin))
    assert dropped
    live = set()
    for xml in (_ROOT / 'common').rglob('*.xml'):
        live |= set(re.findall(r'<record id="(\w+)"', xml.read_text(encoding='utf-8')))
    assert 'view_mcp_user_tree_secretary_pin' in live
    assert not dropped & live


def test_the_pin_leaves_the_address_bar_and_waits():
    take = _fn('takeLinkPin')
    assert 'location.hash' in take
    assert 'typedPin(raw)' in take
    assert 'localStorage.setItem(LINK_PIN, pin)' in take
    assert 'history.replaceState' in take


def test_only_the_installed_app_spends_it():
    spend = _fn('spendLinkPin')
    assert 'localStorage.removeItem(LINK_PIN)' in spend
    assert 'acceptKey()' in spend
    boot = _JS.split('loadBranding().then(function () {')[-1]
    assert boot.index('if (!isStandalone()) return;') < boot.index('if (spendLinkPin()) return;')


def test_the_browser_shows_the_pin_to_paste():
    assert 'id="link-pin"' in _HTML.split('id="install-card"')[1].split('</section>')[0]
    paint = _fn('paintLinkPin')
    assert "isStandalone() ? '' : linkPin()" in paint
    assert 'paintLinkPin()' in _fn('paintGate')
