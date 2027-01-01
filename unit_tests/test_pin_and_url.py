# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
from pathlib import Path
import sys

_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT / 'common'))

from utils.base_host import host_from_base_url  # noqa: E402

from _android import android


def test_host_from_base_url_drops_scheme_and_path():
    assert host_from_base_url('') == ''
    assert host_from_base_url(None) == ''
    assert host_from_base_url(
        'https://odoo.example.com/secretary/',
    ) == 'odoo.example.com'
    assert host_from_base_url(
        'http://odoo19.example.com:8069/web',
    ) == 'odoo19.example.com:8069'
    assert host_from_base_url('odoo.example.com') == (
        'odoo.example.com'
    )


def test_the_address_the_app_asks_for_carries_its_scheme():
    """The app builds its own paths, and it refuses an address with no https."""
    from utils.base_host import origin_from_base_url

    assert origin_from_base_url(
        'https://odoo.example.com/secretary/',
    ) == 'https://odoo.example.com'
    assert origin_from_base_url(
        'http://odoo19.example.com:8069/web',
    ) == 'http://odoo19.example.com:8069'
    # Nothing usable in, nothing invented out.
    assert origin_from_base_url('odoo.example.com') == ''
    assert origin_from_base_url('') == ''


@android
def test_app_url_is_the_file():
    """The link downloads the app. The address is pasted on its own."""
    from utils.base_host import app_install_url

    assert app_install_url('https://odoo.example.com/web') == (
        'https://odoo.example.com/secretary/android/app.apk'
    )
    assert '?' not in app_install_url('https://odoo.example.com')
    assert app_install_url('') == '/secretary/android/app.apk'
    src = (_ROOT / 'common' / 'models' / 'res_config_settings.py').read_text(
        encoding='utf-8',
    )
    assert 'secretary_app_url' in src
    # Settings links to the store. The file stays for the phones that have it.
    assert "'secretary_app_url': PLAY_URL" in src
    from utils.base_host import PLAY_URL
    assert PLAY_URL.endswith('?id=com.patanegra.pns_secretary_app')
    page = (_ROOT / 'common' / 'controllers' / 'secretary.py').read_text(
        encoding='utf-8',
    )
    assert "'/secretary/android/app.apk'" in page
    assert 'def android_install' not in page
    phone = (_ROOT / 'common' / 'models' / 'secretary_phone.py').read_text(
        encoding='utf-8',
    )
    assert "'filename': 'pns_secretary.apk'" in phone
    apk = _ROOT / 'common' / 'static' / 'android' / 'pns_secretary.apk'
    assert apk.is_file()
    assert apk.read_bytes()[:2] == b'PK'
    for name in ('es.po', 'es.po'):
        stack = 'owl1' if name == 'es.po' else 'owl2'
        po = (
            _ROOT / 'stacks' / stack / 'pns_secretary' / 'i18n' / name
        ).read_text(encoding='utf-8')
        assert 'msgid "Secretary on Google Play"' in po
        assert 'msgstr "Secretary en Google Play"' in po
        assert 'already carries' not in po


def test_settings_exposes_copyable_pwa_url():
    src = (_ROOT / 'common' / 'models' / 'res_config_settings.py').read_text(
        encoding='utf-8',
    )
    assert 'secretary_pwa_url' in src
    assert 'secretary_app_base' in src
    # The app asks for the whole address on its first screen. A host with no
    # scheme is pasted in and the app refuses it.
    assert 'origin_from_base_url' in src
    assert 'web.base.url' in src
    assert "/secretary/'" in src or '/secretary/' in src
    for stack, name in (('owl1', 'es.po'), ('owl2', 'es.po')):
        view = (
            _ROOT / 'stacks' / stack / 'pns_secretary' / 'views'
            / 'res_config_settings_mcp_agents_views.xml'
        ).read_text(encoding='utf-8')
        assert 'widget="secretary_copy_char"' in view
        # The block has a whole settings row to itself, so it uses it: at
        # half width the labels came out as a stack of syllables.
        assert 'col-lg-6 o_setting_box' not in view
        assert 'col-lg-3 o_light_label' not in view
        # The PWA is for everyone and comes first. The app is for the phones
        # IT sets up, with the address it asks for right under its link.
        assert view.index('PWA (for everyone)') < view.index('secretary_pwa_url')
        assert view.index('secretary_pwa_url') < view.index(
            'secretary_pwa_web_url',
        ) < view.index(
            'Android app (installed by IT)',
        )
        assert view.index('Android app (installed by IT)') < view.index(
            'secretary_app_url',
        )
        assert view.index('secretary_app_url') < view.index('secretary_app_base')
        assert 'secretary_base_host' not in view
        po = (
            _ROOT / 'stacks' / stack / 'pns_secretary' / 'i18n' / name
        ).read_text(encoding='utf-8')
        assert 'msgid "Android app (installed by IT)"' in po
        assert 'msgid "PWA (for everyone)"' in po
        # Without its reference Odoo leaves the label in English.
        for name_ in (
            'secretary_pwa_url', 'secretary_pwa_web_url', 'secretary_app_url',
        ):
            assert (
                'field_description:pns_secretary.'
                'field_res_config_settings__%s\n' % name_
            ) in po
        assert 'msgid "Odoo address"' in po
        assert 'msgstr "Dirección de Odoo"' in po
    owl1 = (
        _ROOT / 'stacks' / 'owl1' / 'pns_secretary' / 'views'
        / 'res_config_settings_mcp_agents_views.xml'
    ).read_text(encoding='utf-8')
    widget = (
        _ROOT / 'stacks' / 'owl1' / 'pns_secretary' / 'static' / 'src' / 'js'
        / 'copy_char_widget_v14.js'
    ).read_text(encoding='utf-8')
    assert 'navigator.share' not in widget
    assert "target: '_blank'" not in widget
    assert 'Copy to clipboard' in widget
    css = (_ROOT / 'common' / 'static' / 'src' / 'css' / 'copy_char.css').read_text(
        encoding='utf-8',
    )
    assert 'text-overflow: ellipsis' not in css


def test_door_pin_is_gone_api_key_only():
    pin_py = _ROOT / 'common' / 'utils' / 'pin.py'
    assert not pin_py.exists()
    wizard = _ROOT / 'common' / 'models' / 'secretary_pin_wizard.py'
    assert not wizard.exists()
    views_pin = _ROOT / 'common' / 'views' / 'mcp_user_pin_views.xml'
    assert not views_pin.exists()
    views_wiz = _ROOT / 'common' / 'views' / 'secretary_pin_wizard_views.xml'
    assert not views_wiz.exists()
    src = (_ROOT / 'common' / 'models' / 'mcp_user_pin.py').read_text(
        encoding='utf-8',
    )
    assert 'DROP COLUMN' in src
    assert 'secretary_pin_hash' in src
    assert 'fields.Char' not in src
    assert 'action_generate_secretary_pin' not in src
    assert 'looks_like_pin' not in src
    for stack in ('owl1', 'owl2', 'owl3'):
        man = (
            _ROOT / 'stacks' / stack / 'pns_secretary' / '__manifest__.py'
        ).read_text(encoding='utf-8')
        assert 'secretary_pin_wizard_views.xml' not in man
        assert 'mcp_user_pin_views.xml' not in man
        init = (
            _ROOT / 'stacks' / stack / 'pns_secretary' / 'models' / '__init__.py'
        ).read_text(encoding='utf-8')
        assert 'secretary_pin_wizard' not in init
    acl = (_ROOT / 'common' / 'security' / 'ir.model.access.csv').read_text(
        encoding='utf-8',
    )
    assert 'secretary.pin.wizard' not in acl


def test_auth_accepts_api_key_only():
    src = (_ROOT / 'common' / 'utils' / 'auth.py').read_text(encoding='utf-8')
    assert "payload.get('api_key')" in src
    assert "payload.get('pin')" not in src
    assert 'looks_like_pin' not in src
    assert 'secretary_pin_hash' not in src
    assert 'mcp_api_key_hash' in src


def _import_lines(path):
    return [
        line.strip()
        for line in path.read_text(encoding='utf-8').splitlines()
        if line.strip().startswith('from . import ')
    ]


def test_stack_models_init_keeps_common_imports():
    common = _import_lines(_ROOT / 'common' / 'models' / '__init__.py')
    assert common
    for stack in ('owl1', 'owl2', 'owl3'):
        overlay = _import_lines(
            _ROOT / 'stacks' / stack / 'pns_secretary' / 'models' / '__init__.py'
        )
        missing = [name for name in common if name not in overlay]
        assert not missing, '%s overlay dropped %s' % (stack, missing)


@android
def test_pwa_saves_pin_and_does_not_copy_on_talk():
    js = (_ROOT / 'common' / 'static' / 'src' / 'app' / 'js' / 'app.js').read_text(
        encoding='utf-8',
    )
    html = (_ROOT / 'common' / 'static' / 'src' / 'app' / 'index.html').read_text(
        encoding='utf-8',
    )
    assert 'setDrawer(false)' in js
    assert 'acceptKey' in js
    assert 'bad_key' in js
    assert 'This API key or PIN is not valid.' in js
    assert '._redeem_key_pin(' in (
        _ROOT / 'common' / 'controllers' / 'secretary.py'
    ).read_text(encoding='utf-8')
    assert "api_key: apiKey()" in js
    assert "event.request.method !== 'GET'" in (
        _ROOT / 'common' / 'static' / 'src' / 'app' / 'sw.js'
    ).read_text(encoding='utf-8')
    assert 'cancelKey' in js
    assert 'acceptDrawer' in js
    assert 'cancelDoor' in js
    assert 'btn-accept-key' in html
    assert 'btn-cancel-key' in html
    assert 'btn-accept-drawer' in html
    assert 'btn-cancel-pin' in html
    assert 'id="pin-layer"' in html
    assert 'id="pin-card"' not in html.split('<main>')[1].split('</main>')[0]
    assert 'popstate' in js
    assert "secretary: 'app'" in js or 'secretary: "app"' in js
    assert 'history.pushState' in js
    change = js.split('function changeKey')[1].split('function onPopState')[0]
    assert 'showKey()' in change
    assert 'setDrawer(false)' not in change
    assert 'btn-mic' not in html
    assert 'pin-card' in html
    assert 'type="password"' not in html
    assert 'Install or reinstall' in html
    assert 'install_perms' not in html
    assert 'askInstallPermissions' not in js
    assert 'askAndroidPermissions' in js
    # Maps / "here" may ask the browser for a fix. That is not the install gate.
    assert 'function placeNow(' in js
    assert 'navigator.geolocation' in js
    assert 'geoReady' not in js
    assert "method: 'POST'" in js
    assert "text/plain" in js
    # The walkie door is type=http: Odoo 14 would read JSON as JSON-RPC.
    # Accept rides the same door, with the phone's accreditation.
    door = js.split('function headers()')[1].split('function errorText')[0]
    assert "'Content-Type': 'application/json'" not in door
    assert "'Content-Type': 'application/json'" not in js
    assert 'postSession' not in js
    assert "doorFailText" in js
    assert 'install-status' in html
    assert 'install_lead' not in html
    assert 'install_how' not in html
    assert 'Chrome menu' not in html
    assert 'Add to Home Screen' not in html
    assert 'navigator.share' not in html
    assert 'wipeDeviceSecrets' in js
    assert 'secretary_standalone_seen' in js
    assert 'markInstalled' in js
    assert "outcome === 'accepted'" in js
    assert 'secretary_installed_here' in js
    assert 'done-card' in html
    assert 'window.close()' in js
    assert 'justInstalled' in js
    assert 'pointerleave' not in js
    assert 'setPointerCapture' in js
    talk = js.split("els.talk, 'pointerdown'")[1].split("els.talk, 'pointerup'")[0]
    assert 'clipboard' not in talk
    assert 'function copyPlain' not in js
    assert 'navigator.clipboard' not in js
    assert 'setTimeout' not in talk
    assert 'setInterval' not in talk
    assert 'clearTimeout' not in talk
    assert 'inputmode="numeric"' not in html
    assert 'pattern="[0-9]*"' not in html
    css = (_ROOT / 'common' / 'static' / 'src' / 'app' / 'css' / 'app.css').read_text(
        encoding='utf-8',
    )
    assert 'user-select: none' in css
    assert 'touch-action: none' in css
    assert 'white-space: nowrap' in css.split('.session-name')[1].split('}')[0]
    assert 'text-overflow: ellipsis' not in css.split('.talk {')[1].split('.talk.is-on')[0]
    assert 'translateX' in css
    assert 'is-open' in css
    ui = (_ROOT / 'common' / 'utils' / 'pwa_ui.py').read_text(encoding='utf-8')
    assert 'Installed. Open it from the home screen.' in ui
    assert 'install_how' not in ui
    assert 'holding' in js
    assert 'getUserMedia' in js
    assert 'Listening…' in js
    assert "addBubble('assistant', '…')" not in js
    assert 'function addWaitBubble' in js
    assert 'function fillBubble' in js
    assert 'function paintHtml' in js
    assert '.log table' in css
    assert 'function waitDots' in js
    assert 'function showLiveWait' in js
    assert "showLiveWait(t('transcribing', 'Transcribing…'))" in js
    assert 'wait-bar' not in js
    assert 'wait-bar' not in css
    assert 'wait-dots' in js
    assert 'wait-dots' in css
    assert '#00A09D' in css
    assert 'heardFinal +=' not in js
    assert 'finals +=' not in js
    assert 'interim +=' not in js
    assert 'onlyText' in js
    assert 'joinUtterance' not in js
    assert 'beginPress' in js
    assert 'MediaRecorder' in js
    assert 'recognition.continuous' not in js
    assert 'recognition.start' not in js
    assert 'SpeechRecognition' not in js
    assert 'webkitSpeechRecognition' not in js
    assert '/secretary/transcribe' in js
    assert '/secretary/transcribe' in (
        _ROOT / 'common' / 'controllers' / 'secretary.py'
    ).read_text(encoding='utf-8')
    assert 'This browser cannot record audio.' in ui
    assert 'Transcribing…' in ui
    assert 'function playCue' in js
    assert 'function afterCue' not in js
    assert 'afterCue(' not in js
    assert 'function soundOn' in js
    assert 'if (!tryIt && !soundOn(kind)) return Promise.resolve()' in js
    assert "localStorage.getItem(SOUND + kind) !== '0'" not in js
    assert "const NOTE_SOUND = 'secretary_sound_note'" in js
    assert 'function bindSounds' in js
    assert 'class="drawer-sounds"' in html
    assert "playCue(locked ? 'down' : 'up')" not in js
    assert 'lock-talk' not in html
    assert 'id="lock-talk"' not in html
    talk_down = js.split("els.talk, 'pointerdown'")[1].split("els.talk, 'pointerup'")[0]
    assert 'armListen()' in talk_down
    assert "playCue('down')" in js.split('function armListen')[1].split('function recorderMime')[0]
    assert 'startListen()' in js.split('function armListen')[1].split('function recorderMime')[0]
    assert '180' not in js.split('function armListen')[1].split('function recorderMime')[0]
    assert "playCue('down').then" in js.split('function armListen')[1].split('function recorderMime')[0]
    assert "playCue('down')" not in js.split('function startListen')[1].split('function beginPress')[0]
    assert 'cancelListenArm' in js.split('function stopListen')[1].split('async function sendTurn')[0]
    # Release of the mic is silent. The up cue is for a finished capture
    # (photo / pile), not for the end of a voice take.
    assert "playCue('up')" not in js.split('function afterRecord')[1].split('async function transcribeBlob')[0]
    assert "playCue('up')" not in js.split('function stopListen')[1].split('\n    /**')[0]
    assert "playCue('up')" in js.split('function captureCue')[1].split('\n    function ')[0]
    assert "playCue('ready')" in js.split('function applyTurnResult')[1].split(
        'async function attachTurn',
    )[0]
    assert "playCue('ready')" in js.split('function applyTurnResult')[1].split(
        "speak(spoken)",
    )[0]
    assert '380' not in js.split('function applyTurnResult')[1].split(
        'async function attachTurn',
    )[0]
    assert "playCue('ready').then" in js.split('function applyTurnResult')[1].split(
        'async function attachTurn',
    )[0]
    assert 'willStop' not in js
    assert 'let locked' not in js
    assert 'startListen({ resume: true })' not in js
    paint = js.split('function paintListenChrome')[1].split('function abortRecord')[0]
    assert 'heard === listening' in paint
    assert "showLive(t('listening', 'Listening…'))" not in paint
    assert 'function pcmToWav' in js
    assert 'data:audio/wav;base64' in js
    assert 'CUE_URI' in js
    assert 'player.play' in js.split('function playCue')[1].split('let listenArm')[0]
    assert 'new Audio(uri)' in js.split('function playCue')[1].split('let listenArm')[0]
    assert "addEventListener('ended'" in js.split('function playCue')[1].split('let listenArm')[0]
    assert 'function cueUri' in js
    assert "cueUri(kind)" in js.split('function playCue')[1].split('let listenArm')[0]
    pocket = js.split('function tellPocket')[1].split('\n    /**')[0]
    assert 'bridge.tell(brief' in pocket
    # In front: page cue only. Shade only when away.
    assert 'if (appInFront()) return' in pocket.split('bridge.tell')[0]
    assert pocket.index('appInFront()') < pocket.index('bridge.tell')
    assert pocket.index('bridge.tell') < pocket.index('catch')
    assert 'new Notification' in pocket
    assert 'function noteDraftReady' not in js
    applied = js.split('function applyTurnResult')[1].split('async function settleWaitBubble')[0]
    assert 'tellPocket(pocket)' in applied
    front = js.split('function appInFront')[1].split('\n    /**')[0]
    assert 'bridge.inFront()' in front
    assert '__secretaryLooking === false' in front
    assert 'open:' not in js.split('const CUE_URI')[1].split('function soundOn')[0]
    assert 'cuePlayer' not in js
    assert 'function armListen' in js
    assert 'function maybeOpenChirp' not in js
    assert "playCue('open')" not in js
    assert 'maybeOpenChirp()' not in js
    assert 'visibilitychange' in js
    assert 'drawer-edge' in html
    assert 'id="btn-speak"' in html
    assert 'id="btn-speak"' not in html.split('id="dock"')[1]
    assert 'class="mute-slash"' in html
    assert '--icon-on: var(--go)' in css
    assert '#btn-speak.is-off' in css
    assert '.replay.is-off button' in css
    assert '--icon-off' in css
    assert '.speak-face .mute-slash line' in css
    assert ':not(.is-off) .speak-off' in css
    assert 'secretary_speak_out' in js
    assert 'function speakOut' in js
    assert '!speakOut()' in js
    assert 'Speak replies' in js
    assert 'Do not speak replies' in js
    assert "speechSynthesis.speak" in js
    assert 'id="btn-replay-play"' in html
    assert 'id="btn-replay-pause"' in html
    assert 'id="btn-replay-stop"' in html
    assert 'class="top-span"' not in html
    assert 'class="top-trail"' not in html
    assert 'class="top-mid"' not in html
    assert 'class="top-slot"' not in html
    assert 'justify-content: space-between' in css.split('.top {')[1].split('}')[0]
    assert html.index('id="btn-menu"') < html.index('id="btn-session"')
    assert html.index('id="btn-session"') < html.index('id="btn-clear"')
    assert html.index('id="btn-clear"') < html.index('id="btn-speak"')
    assert html.index('id="btn-speak"') < html.index('id="btn-hard-reset"')
    assert 'id="replay"' not in html.split('class="top"')[1].split('</header>')[0]
    assert html.index('id="dock"') < html.index('id="replay"')
    assert html.index('id="replay"') < html.index('id="btn-talk"')
    assert 'class="dock-talk"' in html
    trail = html.split('id="btn-speak"')[1].split('id="btn-hard-reset"')[0]
    assert trail.count('</div>') == 0
    assert 'border-radius: 999px' in css.split('.replay {')[1]
    assert 'min-width: 44px' in css
    assert 'class="drawer-brand"' in html
    assert 'id="drawer-host"' in html
    assert 'id="drawer-version"' in html
    assert 'id="drawer-app"' in html
    assert 'id="drawer-user"' in html
    assert 'id="drawer-email"' in html
    assert 'id="btn-change-url"' in html
    assert "data-ui=\"change_url\"" in html
    assert 'fun editBase()' in (
        _ROOT / 'android' / 'app' / 'src' / 'main' / 'java' / 'com'
        / 'patanegra' / 'pns_secretary_app' / 'NativeNotes.kt'
    ).read_text(encoding='utf-8')
    assert 'bridge.editBase()' in js
    assert 'function paintChangeUrl' in js
    assert '{{pwa_host}}' in html
    assert '{{pwa_module_version}}' in html
    assert "location.hostname" not in js
    assert 'function paintWhoLine' in js
    assert 'paintWhoLine(els.urlRow, els.host, branding.host)' in js
    assert 'onlyText(shownPwa(branding))' in js
    assert 'paintWhoLine(els.verRow, els.verValue, moduleVer)' in js
    assert 'function readAppVersion' in js
    assert 'paintWhoLine(els.appRow, els.appValue, readAppVersion())' in js
    assert '__secretaryAppVersion' in js
    brand_fn = (
        _ROOT / 'common' / 'controllers' / 'secretary.py'
    ).read_text(encoding='utf-8').split('def pwa_branding')[1].split('def pwa_manifest')[0]
    assert "'host'" in brand_fn
    assert "'module_version'" in brand_fn
    assert "'shell'" in brand_fn
    branding_py = (
        _ROOT / 'common' / 'utils' / 'branding.py'
    ).read_text(encoding='utf-8')
    assert 'def installed_module_version(' in branding_py
    assert "('name', '=', SECRETARY_AGENT_CODE)" in branding_py
    assert 'installed_version' in branding_py
    assert 'host_from_base_url' in (
        _ROOT / 'common' / 'utils' / 'branding.py'
    ).read_text(encoding='utf-8')
    assert 'lastSpoken' in js
    assert 'holdPause' in js
    assert 'pieceChar' in js
    assert 'markSpeechPos' in js
    pause = js.split('function replayPause')[1].split('function ')[0]
    assert pause.index('markSpeechPos') < pause.index('cancel')
    assert 'splitSpoken' not in js
    assert 'spokenPieces' not in js
    assert 'function releaseTalk' in js
    assert 'if (!holding) return' in js
    assert 'function isSpeaking' in js
    assert 'function muteListen' in js
    assert 'speakPiece' in js
    assert "replayState === 'paused'" in js
    assert 'speechSynthesis.cancel' in js
    assert 'speak(lastSpoken, true)' not in js
    assert 'function replayBody' in js
    assert 'function plainReply' in js
    assert 'return lastSpoken' in js.split('function replayBody')[1].split('function ')[0]
    assert 'openUnfilledScript' not in js
    play = js.split('function replayPlay')[1].split('function replayPause')[0]
    assert 'replayBody()' in play
    assert '!speakOut() || !lastSpoken' not in play
    assert 'id="voice-hud"' in html
    assert 'id="wave"' in html.split('id="voice-hud"')[1]
    assert 'id="wave"' not in html.split('<main>')[1].split('</main>')[0]
    assert 'id="thread"' in html
    assert 'id="log"' in html.split('id="thread"')[1]
    boot = js.split('loadBranding()')[-1]
    assert 'isStandalone()' in boot.split('loadSession')[0]
    assert "els.appShell.hidden = !app" in js
    assert 'createAnalyser' in js
    assert 'getByteTimeDomainData' in js
    assert 'createMediaStreamSource' in js
    assert 'wavePhase' not in js
    assert 'Math.sin((x + wavePhase' not in js
    assert 'onspeechstart' not in js
    assert 'function bumpHear' in js
    assert 'hearLevel' in js
    assert 'tr.stop()' in js
    assert 'function sampleHear' in js
    assert 'function transcribeBlob' in js
    assert 'function scrollThread' in js
    assert 'els.log.scrollTop' not in js
    assert 'min-height: 0' in css
    assert 'overflow-y: auto' in css
    assert 'margin-top: -56px' not in css
    assert 'id="btn-clear"' in html
    assert 'Clear this chat?' in js
    assert 'backdrop-filter' in css
    assert '--talk-idle: var(--go)' in css
    assert 'background: var(--talk-idle)' in css
    assert '.talk.is-on' in css
    assert 'background: var(--talk)' in css
    dock = css.split('.dock {', 1)[1].split('.top {', 1)[0]
    assert 'justify-content: center' in dock
    assert 'justify-content: space-between' not in dock
    assert 'height: 68px' in dock
    assert '.lock {' not in css
    assert 'flex: 1' not in css.split('.talk {', 1)[1].split('.talk span', 1)[0]
    talk = css.split('.talk {', 1)[1].split('.talk.is-on', 1)[0]
    assert 'white-space: nowrap' in talk
    assert 'height: 48px' in talk
    assert '.talk.is-lock' not in css
    assert 'border-radius: 50%' not in talk
    assert "classList.toggle('is-lock'" not in js.split('function paintTalk')[1].split('function speakOut')[0]
    assert 'id="btn-stop"' not in html.split('id="dock"')[1]
    paint_talk = js.split('function paintTalk')[1].split('function speakOut')[0]
    assert 'locked && recognizing' not in paint_talk
    assert "key = 'stop'" not in paint_talk
    # The words are on the button, not written in from here: both labels
    # share a cell so the pill keeps one width across the two modes.
    assert 'data-ui="hold_to_talk"' in html
    assert 'grid-area: 1 / 1' in css
    assert 'secretary-shell-v{{shell_version}}' in (
        _ROOT / 'common' / 'static' / 'src' / 'app' / 'sw.js'
    ).read_text(encoding='utf-8')


def test_speaker_slash_tilts_like_ai_off():
    """Muted speaker and AI-off draw the same 22px / stroke."""
    html = (_ROOT / 'common' / 'static' / 'src' / 'app' / 'index.html').read_text(
        encoding='utf-8',
    )
    css = (_ROOT / 'common' / 'static' / 'src' / 'app' / 'css' / 'app.css').read_text(
        encoding='utf-8',
    )
    line = 'x1="2" y1="22" x2="22" y2="2"'
    assert html.count(line) == 2
    assert 'x1="2" y1="2" x2="22" y2="22"' not in html
    assert 'class="mute-slash"' in html
    assert 'ai-badge::after' not in css
    assert 'width: 22px' in css.split('.ai-badge .mute-slash,')[1].split('}')[0]
    assert '.speak-face .mute-slash' in css
    assert 'width: 26px' in css.split('.speak-face {')[1].split('}')[0]
    assert 'height: 26px' in css.split('.speak-face {')[1].split('}')[0]


def test_a_new_key_forgets_the_previous_persons_sessions():
    js = (
        _ROOT / 'common' / 'static' / 'src' / 'app' / 'js' / 'app.js'
    ).read_text(encoding='utf-8')
    assert 'function forgetLocalPerson' in js
    door = js.split('async function acceptKey')[1].split('function changeKey')[0]
    assert 'sent !== previous' in door
    assert 'forgetLocalPerson()' in door
    assert door.index('forgetLocalPerson()') < door.index('setItem(KEY')
    assert 'doorBusy' in door
    assert "ok === 'stale'" in door
    assert 'paintDoorBusy(true)' in door
    assert 'if (doorBusy) return' in door
    cancel = js.split('function cancelDoor')[1].split('async function acceptKey')[0]
    assert 'sessionLoadGen += 1' in cancel
    assert 'els.acceptKey.disabled' in js.split('function paintDoorBusy')[1].split(
        'function setDoorStatus',
    )[0]
    assert 'els.cancelDoor.disabled = false' in js
    assert "className = 'draft-spin'" in js.split('function setDoorStatus')[1].split(
        'function showKey',
    )[0]
    gone = js.split('function forgetLocalPerson')[1].split('function wipeDeviceSecrets')[0]
    assert 'removeItem(SID)' in gone
    assert 'removeItem(BATCHES)' in gone
    assert 'sessionLoadGen' in gone
    assert 'removeItem(KEY)' not in gone
    load = js.split('async function loadSession')[1].split('async function clearChat')[0]
    assert "data.error === 'session_missing'" in load
    assert 'removeItem(SID)' in load
    assert 'loadSession.recovering' in load
    assert "return 'kept'" in load
    assert 'sessionLoadGen' in load
    assert "return 'stale'" in load
    assert 'keep.push(li)' in load
    start = js.split('async function startBatch')[1].split('function shrinkPhoto')[0]
    assert 'typedPin(apiKey())' in start
    assert 'doorBusy' in start
