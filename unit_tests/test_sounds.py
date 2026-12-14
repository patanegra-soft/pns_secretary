# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
from pathlib import Path
import sys

_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT / 'common'))

from utils.sounds import (  # noqa: E402
    CUE_KEYS,
    NOTIFICATION_SOUND_NAME,
    notification_sound_url,
    normalize_sounds,
    resolve_sound_file,
    sound_mimetype,
)

from _android import android


def test_cue_keys_live_on_the_user_not_odoo_settings():
    assert CUE_KEYS == ('down', 'up', 'ready', 'note')
    html = (
        _ROOT / 'common' / 'static' / 'src' / 'app' / 'index.html'
    ).read_text(encoding='utf-8')
    drawer = html.split('id="drawer"', 1)[1].split('id="drawer-backdrop"', 1)[0]
    assert 'class="drawer-sounds"' in drawer
    assert 'data-sound="open"' not in drawer
    assert 'sound_open' not in drawer
    for key in CUE_KEYS:
        assert 'data-sound="%s"' % key in drawer
    settings = (
        _ROOT / 'common' / 'models' / 'res_config_settings.py'
    ).read_text(encoding='utf-8')
    owl1 = (
        _ROOT / 'stacks' / 'owl1' / 'pns_secretary' / 'views'
        / 'res_config_settings_mcp_agents_views.xml'
    ).read_text(encoding='utf-8')
    owl2 = (
        _ROOT / 'stacks' / 'owl2' / 'pns_secretary' / 'views'
        / 'res_config_settings_mcp_agents_views.xml'
    ).read_text(encoding='utf-8')
    assert 'secretary_sound' not in settings
    assert 'secretary_sound' not in owl1
    assert 'secretary_sound' not in owl2
    users = (
        _ROOT / 'common' / 'models' / 'res_users.py'
    ).read_text(encoding='utf-8')
    assert 'secretary_sounds = fields.Text' in users
    assert 'def set_secretary_prefs' in users
    assert 'secretary_card_compact = fields.Boolean' in users
    assert 'default=True' in users.split('secretary_card_compact')[1].split('secretary_')[0]
    js = (
        _ROOT / 'common' / 'static' / 'src' / 'app' / 'js' / 'app.js'
    ).read_text(encoding='utf-8')
    assert "const NOTE_SOUND = 'secretary_sound_note'" in js
    assert "localStorage.getItem(SOUND" not in js
    assert "postJson('/secretary/prefs'" in js
    opened = js.split('function soundOn')[1].split('function paintSounds')[0]
    assert "kind === 'open'" in opened
    assert 'return false' in opened
    bind = js.split('function bindSounds')[1].split('function cueUri')[0]
    assert 'setSoundOn' not in bind
    assert 'function commitSounds' in js
    assert 'function acceptDrawer' in js
    accept = js.split('function acceptDrawer')[1].split('function cancelKey')[0]
    assert 'commitSounds()' in accept
    assert 'commitLayout()' in accept
    assert 'commitCardCompact()' in accept
    assert 'savePrefs()' in accept
    cancel = js.split('function cancelKey')[1].split('function showKey')[0]
    assert 'paintSounds()' in cancel
    assert 'paintLayout()' in cancel
    assert 'commitSounds()' not in cancel
    assert 'branding.sounds' not in js
    assert "closest('input, button, textarea, a, label')" in js
    ctrl = (
        _ROOT / 'common' / 'controllers' / 'secretary.py'
    ).read_text(encoding='utf-8')
    brand = ctrl.split('def pwa_branding')[1].split('def pwa_manifest')[0]
    assert "'notification_sound'" in brand
    assert "'open_sound'" not in brand
    assert "'sounds'" not in brand
    assert notification_sound_url(3) == (
        '/secretary/sounds/notification.mp3?v=3'
    )
    sw = (
        _ROOT / 'common' / 'static' / 'src' / 'app' / 'sw.js'
    ).read_text(encoding='utf-8')
    assert "/secretary/sounds/" in sw
    shown = sw.split('function showJobNote')[1].split('function noteIfAway')[0]
    assert 'silent: true' in shown
    assert "type: 'play-note'" in shown
    assert '/secretary/sounds/notification.mp3' in shown
    ui = (_ROOT / 'common' / 'utils' / 'pwa_ui.py').read_text(encoding='utf-8')
    assert "_('Options')" in ui
    assert "_('Activation sound')" not in ui
    assert "_('Menu layout')" in ui
    assert 'tonePcm(880, 140, 0.55' not in js
    assert 'tonePcm(1040, 200, 0.6' not in js
    assert 'tonePcm(720, 70, 0.26' in js
    assert 'tonePcm(440, 80, 0.24' in js
    assert "kind === 'open' ? 1 : 0.7" not in js


def test_a_missing_sound_key_is_on():
    assert normalize_sounds(None) == {
        'down': True, 'up': True, 'ready': True, 'note': True,
    }
    assert normalize_sounds({'down': False})['down'] is False
    assert normalize_sounds({'down': False})['up'] is True


def test_notification_sound_is_the_one_served():
    served = (
        _ROOT / 'common' / 'static' / 'src' / 'app' / 'sounds'
        / NOTIFICATION_SOUND_NAME
    )
    source = _ROOT / 'docs' / 'stcommunicator.mp3'
    assert served.is_file()
    if source.is_file():
        assert served.read_bytes() == source.read_bytes()
    assert served.read_bytes().startswith(b'ID3')
    assert Path(resolve_sound_file(NOTIFICATION_SOUND_NAME)).resolve() == (
        served.resolve()
    )
    assert resolve_sound_file('../notification.mp3') is None
    assert resolve_sound_file('open.mp3') is None
    assert resolve_sound_file('missing.mp3') is None


def test_a_cue_is_served_as_what_the_file_is():
    """A file labelled by hand is a mute cue read as a broken app."""
    assert sound_mimetype(NOTIFICATION_SOUND_NAME) == 'audio/mpeg'
    ctrl = (
        _ROOT / 'common' / 'controllers' / 'secretary.py'
    ).read_text(encoding='utf-8')
    assert 'sound_mimetype(name)' in ctrl
    assert "_file_response(path, 'audio/mpeg')" not in ctrl


def test_the_speaker_off_is_the_whole_app_quiet():
    """It is the switch pressed on the way into a meeting.

    Read as «no voice» it let the beeps through, so the app still made a
    noise out of a pocket it had just been told to shut up in — and the
    drawer is not something anybody opens in that moment.
    """
    js = (
        _ROOT / 'common' / 'static' / 'src' / 'app' / 'js' / 'app.js'
    ).read_text(encoding='utf-8')
    cue = js.split('function playCue')[1].split('\n    let listenArm')[0]
    assert 'if (!tryIt && kind !== \'note\' && !speakOut()) return Promise.resolve();' in cue
    assert 'function playCue(kind, tryIt, keep)' in js
    arm = js.split('function armListen')[1].split('\n    function ')[0]
    assert "!soundOn('down') || !speakOut()" in arm


@android
def test_the_speaker_stops_at_the_edge_of_the_page():
    """It silences the phone in your hand, not the one in your pocket.

    The note exists because nobody is looking at the screen; reading the
    speaker there would mute the one sound that had somewhere to be.
    """
    kt = (
        _ROOT / 'android' / 'app' / 'src' / 'main' / 'java' / 'com'
        / 'patanegra' / 'pns_secretary_app' / 'MainActivity.kt'
    ).read_text(encoding='utf-8')
    assert 'secretary_speak_out' not in kt
    assert 'const val CUE_KEY = "secretary_sound_note"' in kt
    assert 'const val CUE_URL_KEY = "secretary_sound_note_url"' in kt
    assert 'title, cue != "0"' in kt
    notes = (
        _ROOT / 'android' / 'app' / 'src' / 'main' / 'java' / 'com'
        / 'patanegra' / 'pns_secretary_app' / 'Notes.kt'
    ).read_text(encoding='utf-8')
    native = (
        _ROOT / 'android' / 'app' / 'src' / 'main' / 'java' / 'com'
        / 'patanegra' / 'pns_secretary_app' / 'NativeNotes.kt'
    ).read_text(encoding='utf-8')
    assert 'RingtoneManager' not in notes
    # The pocket note must show. Marking it silent hid the icon and the
    # text on the phone; the cue is still played by hand, next to it.
    # The ongoing watch note stays silent: it is the price of the service.
    reply = notes.split('private fun post(')[1].split('\n    fun clearReply')[0]
    watch = notes.split('fun waiting(')[1].split('\n    /**')[0]
    assert '.setSilent(true)' not in reply
    assert '.setSilent(true)' in watch
    assert 'R.string.reply_ready' not in notes
    assert 'fun keepCue' in notes
    assert 'fun cueUrl' in notes
    assert 'if (soundUrl == null) return' in notes
    assert 'Thread.sleep' not in notes
    assert 'fun setCue' in native
    assert 'fun playCue' in native
    assert 'fun tell(' in native
    assert 'tellAway(said, play)' in native
    js = (
        _ROOT / 'common' / 'static' / 'src' / 'app' / 'js' / 'app.js'
    ).read_text(encoding='utf-8')
    assert "const NOTE_SOUND_URL = 'secretary_sound_note_url'" in js
    assert 'function handNoteToShell' in js
    assert 'bridge.setCue(url)' in js
    cue = js.split('function playCue')[1].split('\n    let listenArm')[0]
    assert 'bridge.playCue(noteCueUrl())' in cue
    watch = (
        _ROOT / 'android' / 'app' / 'src' / 'main' / 'java' / 'com'
        / 'patanegra' / 'pns_secretary_app' / 'TurnWatchService.kt'
    ).read_text(encoding='utf-8')
    assert 'Notes.cueUrl(this)' in watch
    assert 'Notes.keepCue' in watch
    assert 'EXTRA_SOUND' in watch
    assert '/secretary/sounds/notification.mp3' not in watch
    assert 'if (cue) Notes.playCue(this, brand?.notificationSound)' not in watch


def test_changing_side_is_as_quiet_as_muting_the_speaker():
    """One beep per thing that happens; the badge already says which mode."""
    js = (
        _ROOT / 'common' / 'static' / 'src' / 'app' / 'js' / 'app.js'
    ).read_text(encoding='utf-8')
    assert "playCue('mode')" not in js
    assert "kind === 'mode'" not in js
    html = (
        _ROOT / 'common' / 'static' / 'src' / 'app' / 'index.html'
    ).read_text(encoding='utf-8')
    assert 'data-sound="mode"' not in html
    ui = (_ROOT / 'common' / 'utils' / 'pwa_ui.py').read_text(encoding='utf-8')
    assert 'AI mode sound' not in ui
    for cat in (
        _ROOT / 'stacks' / 'owl1' / 'pns_secretary' / 'i18n' / 'es.po',
        _ROOT / 'stacks' / 'owl2' / 'pns_secretary' / 'i18n' / 'es.po',
    ):
        assert 'Sonido de modo IA' not in cat.read_text(encoding='utf-8')
