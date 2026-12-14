# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""The PWA's back button and the phone's back walk the same stack."""
from pathlib import Path

_APP = Path(__file__).resolve().parents[1] / 'common' / 'static' / 'src' / 'app'
_JS = (_APP / 'js' / 'app.js').read_text(encoding='utf-8')
_HTML = (_APP / 'index.html').read_text(encoding='utf-8')
_CSS = (_APP / 'css' / 'app.css').read_text(encoding='utf-8')


def _fn(name):
    return _JS.split('function %s(' % name)[1].split('\n    function ')[0]


def test_the_button_is_in_the_dock_and_starts_hidden():
    dock = _HTML.split('id="dock"')[1].split('</footer>')[0]
    assert 'id="btn-back"' in dock
    button = dock.split('id="btn-back"')[1].split('>')[0]
    assert 'hidden' in button
    assert 'data-ui-aria="back"' in button


def test_the_android_shell_keeps_its_own_back():
    paint = _fn('paintBack')
    assert '!shellApp()' in paint
    assert 'canGoBack()' in paint
    assert "els.back.hidden = !show" in paint


def test_the_button_takes_the_same_step_as_the_phone():
    go = _fn('goBack')
    assert 'history.back()' in go
    assert 'consumeBack()' in go
    assert "on(els.back, 'click'" in _JS
    pop = _JS.split('function onPopState(')[1].split('function goBack(')[0]
    for name in ('fab', 'share', 'card', 'key', 'drawer', 'picture', 'batch-face'):
        assert "name === '%s'" % name in pop


def test_what_closes_from_the_ui_gives_its_step_back():
    assert "enterLayer('fab')" in _fn('setFabOpen')
    assert "leaveLayer('fab')" in _fn('setFabOpen')
    assert "enterLayer('share')" in _fn('openShareMenu')
    assert "leaveLayer('share')" in _fn('closeShareMenu')
    assert 'syncCardLayer()' in _fn('paintHands')
    # One flag would lose the second of two steps queued together.
    assert 'navLock' not in _JS
    assert 'navSkip' in _fn('leaveLayerFromUi')


def test_a_waiting_card_asks_before_it_goes():
    ask = _fn('askCancelCard')
    assert 'phoneWorking()' in ask
    assert 'askCancelDraft()' in ask
    assert 'askCancelList()' in ask


def test_the_round_button_steps_up_for_it():
    assert 'body.has-back .fab' in _CSS
    assert '.nav-back[hidden]' in _CSS
