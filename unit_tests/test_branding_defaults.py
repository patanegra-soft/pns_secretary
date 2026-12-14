# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
from pathlib import Path
import sys

_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT / 'common'))

from utils.branding import (  # noqa: E402
    installed_module_version,
    looks_like_svg,
    pwa_cache_token,
    pwa_one_line,
    read_default_icon,
    _solid_png,
)


def test_default_name_and_icp_keys():
    src = (_ROOT / 'common' / 'utils' / 'branding.py').read_text(encoding='utf-8')
    assert "DEFAULT_PWA_NAME = 'PNS Secretary'" in src
    assert "ICP_PWA_NAME = 'pns_secretary.pwa_name'" in src
    assert "ICP_PWA_ASSET_VERSION = 'pns_secretary.pwa_asset_version'" in src
    assert 'display_product_name(env)' not in src


def test_agent_seed_is_inference_secretary():
    xml = (_ROOT / 'common' / 'data' / 'ai_agent_data.xml').read_text(encoding='utf-8')
    assert '<field name="code">pns_secretary</field>' in xml
    assert 'agent_type">inference</field>' in xml
    assert '@pns_ai_mcp' in xml
    assert '@pns_secretary' in xml
    assert 'self_secretary' in xml
    assert 'pns_ai_chatboo' not in xml
    assert 'is_agent_conversational' in xml


def test_pwa_sw_is_network_first_for_brand():
    sw = (_ROOT / 'common' / 'static' / 'src' / 'app' / 'sw.js').read_text(
        encoding='utf-8',
    )
    assert '/secretary/pwa/manifest' in sw
    assert 'network-first' in sw or 'liveBrand' in sw
    assert 'cache.addAll' not in sw
    assert 'cache.put' in sw
    html = (
        _ROOT / 'common' / 'static' / 'src' / 'app' / 'index.html'
    ).read_text(encoding='utf-8')
    assert "updateViaCache: 'none'" in html


def test_default_pwa_icons_are_png():
    for name in ('icon-192.png', 'icon-512.png'):
        raw = (
            _ROOT / 'common' / 'static' / 'src' / 'app' / 'icons' / name
        ).read_bytes()
        assert raw.startswith(b'\x89PNG')
    assert read_default_icon(192).startswith(b'\x89PNG')
    assert read_default_icon(512).startswith(b'\x89PNG')
    assert _solid_png(48).startswith(b'\x89PNG')
    js = (
        _ROOT / 'common' / 'static' / 'src' / 'app' / 'js' / 'app.js'
    ).read_text(encoding='utf-8')
    assert 'install_failed' in js
    fn = js.split('function promptInstall')[1].split("on(els.install, 'click'")[0]
    assert 'serviceWorker.ready' not in fn
    assert '.prompt()' in fn
    html = (
        _ROOT / 'common' / 'static' / 'src' / 'app' / 'index.html'
    ).read_text(encoding='utf-8')
    assert 'disabled' in html.split('id="btn-install"')[1].split('>')[0]
    ctrl = (
        _ROOT / 'common' / 'controllers' / 'secretary.py'
    ).read_text(encoding='utf-8')
    assert "'purpose': 'any'" in ctrl
    assert 'maskable' not in ctrl
    src = (_ROOT / 'common' / 'utils' / 'pwa_ui.py').read_text(encoding='utf-8')
    assert "_('Installation failed. Reload this page and try again.')" in src


def test_short_name_keeps_its_suffix():
    assert pwa_one_line('Secretaria ACME') == 'Secretaria ACME'
    assert pwa_one_line('Secretaria\nACME') == 'Secretaria ACME'
    assert pwa_one_line('') == 'PNS Secretary'
    src = (_ROOT / 'common' / 'utils' / 'branding.py').read_text(encoding='utf-8')
    assert 'name[:12]' not in src
    settings = (
        _ROOT / 'common' / 'models' / 'res_config_settings.py'
    ).read_text(encoding='utf-8')
    assert 'fields.Text' in settings
    assert 'Press Enter for a second line' in settings
    assert 'default=DEFAULT_PWA_NAME' in settings
    assert 'secretary_identity' in settings
    assert 'secretary_pwa_name' in settings
    css = (_ROOT / 'common' / 'static' / 'src' / 'app' / 'css' / 'app.css').read_text(
        encoding='utf-8',
    )
    assert 'pre-line' in css
    assert '.drawer-brand' in css
    assert '.replay button' in css
    html = (_ROOT / 'common' / 'static' / 'src' / 'app' / 'index.html').read_text(
        encoding='utf-8',
    )
    assert '{{pwa_heading}}' in html
    header = html.split('<header', 1)[1].split('</header>', 1)[0]
    drawer = html.split('id="drawer"', 1)[1]
    assert 'id="app-heading"' not in header
    assert 'id="app-heading"' in drawer
    assert 'class="drawer-brand"' in drawer
    assert 'id="drawer-host"' in drawer
    assert '{{pwa_host}}' in drawer
    assert 'id="drawer-version"' in drawer
    assert '{{pwa_module_version}}' in drawer
    assert 'id="drawer-app"' in drawer


def test_installed_module_version_reads_ir_module():
    assert installed_module_version(None) == ''

    class _Row:
        installed_version = '14.0.1.0.260'

    class _Modules:
        def sudo(self):
            return self

        def search(self, domain, limit=1):
            assert domain == [('name', '=', 'pns_secretary')]
            assert limit == 1
            return _Row()

    class _Env(dict):
        def __getitem__(self, key):
            assert key == 'ir.module.module'
            return _Modules()

    assert installed_module_version(_Env()) == '14.0.1.0.260'
    # The phone cache follows the walkie files and the icon counter.
    # The Odoo module version is what the drawer shows, not an update.
    one = pwa_cache_token({
        'module_version': '14.0.1.0.262',
        'version': 3,
    })
    other = pwa_cache_token({
        'module_version': '14.0.1.0.999',
        'version': 3,
    })
    bumped = pwa_cache_token({
        'module_version': '14.0.1.0.262',
        'version': 4,
    })
    assert one == other
    assert one != bumped
    assert one.endswith('.3')
    assert '14.0.1.0.262' not in one


def test_pwa_ui_labels_are_marked_for_gettext():
    src = (_ROOT / 'common' / 'utils' / 'pwa_ui.py').read_text(encoding='utf-8')
    assert "_('Press to talk')" in src
    assert "_('Aut')" in src
    assert "_('Ses')" in src
    assert "_('Play')" in src
    assert "_('Pause')" in src
    assert "_('Speak replies')" in src
    assert "_('Options')" in src
    assert "_('Menu layout')" in src
    assert "_('Activation sound')" not in src
    assert "_('URL')" in src
    assert "_('PWA version')" in src
    assert "_('APK version')" in src
    assert "_('User')" in src
    assert "_('Email')" in src
    assert "_('Do not speak replies')" in src
    assert "_('Accept')" in src
    assert "_('Cancel')" in src
    assert "_('Thinking…')" in src
    assert "_('Generation cancelled.')" in src
    assert "_('Cancel generation?')" in src
    assert "_('Yes, cancel')" in src
    assert "_('Keep waiting')" in src
    assert "_('Pending authorizations')" in src
    assert "_('No pending authorizations.')" in src
    assert "_('Share')" in src
    assert "_('Copy JSON')" not in src
    assert "_('The note queue is full. Wait a moment.')" not in src
    assert "_('Sessions')" in src
    assert "_('New session')" in src
    assert "_('Choose one')" in src
    assert "_('There are more than %s records. Refine the search.')" in src
    assert "_('Immediate mode')" not in src
    assert "_('Queue mode')" not in src
    assert "_('Hide')" not in src
    assert "_('Show')" not in src
    assert "_('Lock')" not in src
    assert "_('Talk')" not in src
    assert "_('Listening…')" in src
    assert "_('No speech heard.')" in src
    assert "_('Transcribing…')" in src
    assert "_('This browser cannot record audio.')" in src
    assert "_('Clear chat')" in src
    assert "_('Clear this chat?')" in src
    ctrl = (
        _ROOT / 'common' / 'controllers' / 'secretary.py'
    ).read_text(encoding='utf-8')
    assert 'pwa_ui_labels' in ctrl
    assert 'user=None' in src
    assert 'user.sudo().lang' in src
    assert 'function applyLocale' in (
        _ROOT / 'common' / 'static' / 'src' / 'app' / 'js' / 'app.js'
    ).read_text(encoding='utf-8')
    assert "ctx['lang']" in (
        _ROOT / 'common' / 'utils' / 'auth.py'
    ).read_text(encoding='utf-8')
    assert '_pwa_locale' in ctrl
    assert 'user=env.user' in ctrl
    assert "_('Install %s')" in src
    html = (_ROOT / 'common' / 'static' / 'src' / 'app' / 'index.html').read_text(
        encoding='utf-8',
    )
    assert '{{pwa_name}}' in html
    assert '/secretary/pwa/manifest?v={{pwa_ver}}' in html
    assert '/secretary/app.css' in html
    assert '/secretary/app.js' in html
    assert 'id="install-card"' in html
    assert 'id="storefront"' in html
    assert 'id="app-shell"' in html
    assert 'hidden' in html.split('id="app-shell"')[1].split('>')[0]
    assert html.index('id="storefront"') < html.index('id="app-shell"')
    store = html.split('id="storefront"')[1].split('id="app-shell"')[0]
    assert 'id="install-card"' in store
    assert 'id="thread"' not in store
    assert 'id="pin-card"' in html
    assert 'type="password"' not in html
    assert 'id="secretary-pin"' in html
    assert 'Share' not in html
    assert 'isStandalone' in (
        _ROOT / 'common' / 'static' / 'src' / 'app' / 'js' / 'app.js'
    ).read_text(encoding='utf-8')
    assert 'secretary_css' in ctrl
    assert 'hidden' not in html.split('id="install-card"')[1].split('>')[0]
    assert 'PNS Secretary' not in html
    assert '_pwa_index_html' in ctrl


def test_svg_is_not_a_pwa_icon():
    assert looks_like_svg(b'<svg xmlns="http://www.w3.org/2000/svg"></svg>')
    assert looks_like_svg(b'<?xml version="1.0"?><svg></svg>')
    assert not looks_like_svg(b'\x89PNG\r\n\x1a\n')
    settings = (
        _ROOT / 'common' / 'models' / 'res_config_settings.py'
    ).read_text(encoding='utf-8')
    assert 'The PWA icon must be a PNG or JPEG, not an SVG.' in settings


def test_es_pwa_chrome_follows_pin_user_catalog():
    catalogs = (
        _ROOT / 'stacks' / 'owl1' / 'pns_secretary' / 'i18n' / 'es.po',
        _ROOT / 'stacks' / 'owl2' / 'pns_secretary' / 'i18n' / 'es.po',
    )
    for path in catalogs:
        po = path.read_text(encoding='utf-8').replace('\r\n', '\n')
        assert 'msgid "Press to talk"\nmsgstr "Pulsa para hablar"' in po
        assert 'Push to talk' not in po
        assert 'Push & talk' not in po
        assert 'Pulsar y hablar' not in po
        # The two chips read the same in both languages.
        assert 'msgid "Aut"\nmsgstr "Aut"' in po
        assert 'msgid "Ses"\nmsgstr "Ses"' in po
        assert 'Hold to talk' not in po
        assert 'Mantén pulsado' not in po
        assert 'msgid "Settings"\nmsgstr "Ajustes"' in po
        assert 'msgid "Options"\nmsgstr "Opciones"' in po
        assert 'msgid "Email"\nmsgstr "Correo"' in po
        assert 'msgid "Menu layout"\nmsgstr "Despliegue del menú"' in po
        assert 'msgid "Activation sound"' not in po
        assert 'msgid "Change key"\nmsgstr "Cambiar clave"' in po
        assert 'msgid "Lock"\nmsgstr "Bloquear"' not in po
        assert 'msgid "Cancel generation?"\nmsgstr "¿Cancelar la generación?"' in po
        assert 'msgid "Yes, cancel"\nmsgstr "Sí, cancelar"' in po
        assert 'msgid "Keep waiting"\nmsgstr "Seguir esperando"' in po
        assert 'msgid "Pending authorizations"\nmsgstr "Autorizaciones pendientes"' in po
        assert 'msgid "No pending authorizations."\nmsgstr "No hay autorizaciones pendientes."' in po
        assert 'msgid "Share"\nmsgstr "Compartir"' in po
        assert 'msgid "Copy JSON"' not in po
        assert 'msgid "Accepted: %s"\nmsgstr "Aceptadas: %s"' in po
        assert 'msgid "Cancelled: %s"\nmsgstr "Canceladas: %s"' in po
        assert 'msgid "Sessions"\nmsgstr "Sesiones"' in po
        assert 'msgid "New session"\nmsgstr "Nueva sesión"' in po
        assert 'msgid "Choose one"\nmsgstr "Elige una"' in po
        assert 'msgid "Immediate mode"' not in po
        assert 'msgid "Queue mode"' not in po
        assert 'The note queue is full' not in po
        assert 'msgid "Hide"' not in po
        assert 'msgid "Show"' not in po
        assert 'msgid "Reply ready."\nmsgstr "Respuesta lista."' in po
        assert 'msgid "Secretary"\nmsgstr "Secretary"' in po
        assert 'msgid "Odoo address"\nmsgstr "Dirección de Odoo"' in po
        assert 'msgid "Play"\nmsgstr "Reproducir"' in po
        assert 'msgid "Pause"\nmsgstr "Pausa"' in po
        assert (
            'msgid "Installation failed. Reload this page and try again."\n'
            'msgstr "La instalación ha fallado. Recarga esta página e inténtalo de nuevo."'
        ) in po
        assert 'Secretaría' not in po
