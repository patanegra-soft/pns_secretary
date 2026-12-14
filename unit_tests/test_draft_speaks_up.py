# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""A script waiting on you says so out loud, not only on the card."""
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_JS = (
    _ROOT / 'common' / 'static' / 'src' / 'app' / 'js' / 'app.js'
).read_text(encoding='utf-8')


def _fn(name):
    return _JS.split('function %s(' % name)[1].split('\n    /**')[0]


def test_what_is_still_owed_is_said_and_not_only_written():
    """Dictated walking, a card that prints it and stops is a dead end.

    You find out at the bottom of a long dictation that it had been
    sitting there waiting for the customer all along.
    """
    tells = _fn('draftTells')
    assert 'resultCue().then(function () { speak(say); })' in tells
    assert 'speak(say)' in tells
    assert 'tellPocket(say)' in tells
    # Nothing to say, nothing said: no beep over an empty card.
    assert 'if (!card.note) return;' in tells
    waits = _fn('draftWaits')
    assert 'card.note = says' in waits
    assert 'draftTells(says)' not in waits
    assert 'warnLater(card, says)' in waits
    assert 'setTimeout(fire, wait)' in _fn('warnLater')
    assert "t('draft_owed'" in waits
    assert "t(\n                'draft_owed_more'" in waits or "t('draft_owed_more'" in waits
    assert 'owed.length === 1' in waits
    assert "owed.join(', ')" not in waits


def test_why_it_stopped_is_said_too():
    """The one thing worth hearing is the reason it did not go through."""
    stopped = _fn('draftStopped')
    assert 'draftTells(onlyText(text) || t(' in stopped
    assert "'draft_failed'" in stopped


def test_a_list_to_pick_from_is_announced():
    found = _JS.split('async function findSay')[1].split('\n    async function ')[0]
    assert "draftTells(t('draft_which'" in found
    shown = _JS.split('function showDraft')[1].split('\n    /**')[0]
    assert 'draft_change' not in shown
    assert 'paintDraft();' in shown.split('draft.record && !draft.touched')[1].split('draft.touched')[0]
    pick = _JS.split('function paintPickOne')[1].split('\n    function ')[0]
    assert "t('pick_one'" in pick
    assert 'foldWrap(list' in pick
    run = _JS.split('async function listRun(')[1].split('\n    /**')[0]
    assert "t('pick_one'" in run
    assert "t('draft_more'" not in run
    assert 'overLimitNote(data)' in run


def test_a_card_just_opened_is_not_read_as_already_missing_everything():
    """The first sentence is what those fields are for."""
    shown = _JS.split('function showDraft')[1].split('\n    /**')[0]
    assert 'else if (draft.touched)' in shown
    told = shown.split('else if (draft.touched)')[1].split('draftDone')[0]
    assert 'draftWaits();' in told
    # The spoken list is the branch where a sentence already landed.
    # The card just opened only paints, or the button opens nothing.
    assert told.index('draftWaits();') < told.index('} else {')
    assert told.index('} else {') < told.index('paintDraft();')


def test_browsing_an_edit_does_not_ask_what_changed():
    """The title and the talk button already say it is an edit."""
    waits = _fn('draftWaits')
    assert 'draft_change' not in waits
    assert 'Say what changed' not in _JS


def test_the_speaker_switch_still_rules_it():
    """Muted is muted: the card is all there is, and that is the deal."""
    speak = _fn('speak')
    assert 'if (!speakOut()) return;' in speak
    cue = _JS.split('function playCue')[1].split('\n    let listenArm')[0]
    assert '!speakOut()' in cue
    assert 'appInFront()' in cue
    speak = _fn('speak')
    assert 'if (!appInFront()) return;' in speak


def test_a_spoken_warning_waits_and_the_card_does_not():
    """The sentence on the card is immediate. The voice waits, then gives up
    if you start talking again. Missing fields and a finished card share it.
    """
    waits = _fn('draftWaits')
    assert 'warnLater(card, says)' in waits
    assert 'draftTells(says)' not in waits
    later = _fn('warnLater')
    assert 'warnDelayMs()' in later
    assert 'setTimeout(fire, wait)' in later
    pause = _fn('warnDelayMs')
    assert 'branding.warn_delay_seconds' in pause
    assert "n === 0" in pause
    down = _JS.split("on(els.talk, 'pointerdown'")[1].split("on(els.talk")[0]
    assert 'cancelWarnSpeech()' in down
    tells = _fn('draftTells')
    assert 'cancelWarnSpeech()' in tells
    door = (
        _ROOT / 'common' / 'controllers' / 'secretary.py'
    ).read_text(encoding='utf-8')
    assert "'warn_delay_seconds': self._warn_delay_seconds(env)" in door
    shown = _JS.split('function showDraft')[1].split('\n    /**')[0]
    sent = shown.split('if (draft.sent)')[1].split('if (draft.record')[0]
    assert 'warnLater(draft, draft.note)' in sent
    assert 'draftTells' not in sent
    settle = _fn('settleDraft')
    assert 'warnLater(draft, draft.note)' in settle


def test_zero_says_the_warning_at_once_and_a_blank_waits_ten():
    import importlib.util
    path = _ROOT / 'common' / 'utils' / 'warn_delay.py'
    spec = importlib.util.spec_from_file_location('warn_delay', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.warn_delay_seconds(None) == 10

    class Params:
        values = {}

        def sudo(self):
            return self

        def get_param(self, key):
            return self.values.get(key, '')

    params = Params()
    env = {'ir.config_parameter': params}
    assert mod.warn_delay_seconds(env) == 10
    params.values['pns_secretary.owed_pause'] = '8'
    assert mod.warn_delay_seconds(env) == 8
    params.values['pns_secretary.warn_delay_seconds'] = '0'
    assert mod.warn_delay_seconds(env) == 0
    params.values['pns_secretary.warn_delay_seconds'] = '3'
    assert mod.warn_delay_seconds(env) == 3
    params.values['pns_secretary.warn_delay_seconds'] = '-3'
    assert mod.warn_delay_seconds(env) == 10
    params.values['pns_secretary.warn_delay_seconds'] = ''
    params.values['pns_secretary.owed_pause'] = '0'
    assert mod.warn_delay_seconds(env) == 0
