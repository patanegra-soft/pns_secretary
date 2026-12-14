# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]


def test_uninstall_hook_wipes_runtime_and_skips_upgrade():
    hooks = (_ROOT / 'common' / 'hooks.py').read_text(encoding='utf-8')
    assert 'def uninstall_hook' in hooks
    assert 'secretary.session' in hooks
    assert 'secretary.turn.job' in hooks
    assert 'secretary.push.subscription' in hooks
    assert 'secretary_pin_hash' not in hooks
    assert "pns_secretary.%" in hooks
    assert 'uninstall_factory_knowledge_for_module' in hooks
    assert "'pns_secretary'" in hooks
    assert 'Upgrade' in hooks or '-u' in hooks
    for stack in ('owl1', 'owl2', 'owl3'):
        init = (
            _ROOT / 'stacks' / stack / 'pns_secretary' / '__init__.py'
        ).read_text(encoding='utf-8')
        man = (
            _ROOT / 'stacks' / stack / 'pns_secretary' / '__manifest__.py'
        ).read_text(encoding='utf-8')
        assert 'from .hooks import uninstall_hook' in init
        assert "'uninstall_hook': 'uninstall_hook'" in man


def test_pwa_wipes_on_uninstall_signal_not_on_reinstall_click():
    js = (
        _ROOT / 'common' / 'static' / 'src' / 'app' / 'js' / 'app.js'
    ).read_text(encoding='utf-8')
    html = (
        _ROOT / 'common' / 'static' / 'src' / 'app' / 'index.html'
    ).read_text(encoding='utf-8')
    assert 'secretary_standalone_seen' in js
    assert 'function wipeDeviceSecrets' in js
    assert 'function wipeIfChromeSeesUninstall' in js
    assert 'wipeIfChromeSeesUninstall();' in js
    install_click = js.split("on(els.install, 'click'")[1].split('});', 1)[0]
    assert 'wipeDeviceSecrets' not in install_click
    assert 'wipeIfChromeSeesUninstall' not in install_click
    assert 'Install or reinstall' in html
    reset = js.split("on(els.reset, 'click'")[1].split('});', 1)[0]
    assert 'offerAppUpdate' in reset
    offer = js.split('function offerAppUpdate')[1].split('function paintWho')[0]
    assert 'installUpdate' in offer
    assert offer.index('installUpdate') < offer.index("t('update_confirm'")
    assert 'askConfirm' in offer
    assert 'window.confirm' not in js
    wipe = js.split('async function updateApp')[1].split('function takeInstallEvent')[0]
    assert 'localStorage.clear' not in wipe
    assert 'removeItem(SID)' not in wipe
    assert 'unregister' not in wipe
    assert "sessionStorage.setItem('secretary_app_update', '1')" in wipe
    guard = js.split('function wipeIfChromeSeesUninstall')[1].split('function justInstalled')[0]
    assert 'updatingApp()' in guard
