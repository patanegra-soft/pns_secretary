# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""Home is pressed, the turn is not lost.

Android freezes the web view the moment the app goes to the back, which
cuts the stream the reply comes down. Read as a failure, two of those
ended the turn with «Network error» and threw its number away: the server
went on thinking and the answer had nowhere to land.
"""
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_JS = (
    _ROOT / 'common' / 'static' / 'src' / 'app' / 'js' / 'app.js'
).read_text(encoding='utf-8')
_UI = (_ROOT / 'common' / 'utils' / 'pwa_ui.py').read_text(encoding='utf-8')


def _fn(name):
    return _JS.split('function %s(' % name)[1].split('\n    /**')[0]


def test_a_broken_stream_is_told_apart_from_a_finished_turn():
    """The server is asked which of the two it is, rather than assumed."""
    stands = _fn('settleWaitBubble')
    assert "return 'live'" in stands
    assert "return 'done'" in stands
    assert "return 'lost'" in stands


def test_a_server_out_of_reach_is_not_a_turn_that_is_gone():
    """Unreachable costs nothing to wait on; forgetting costs the answer."""
    stands = _fn('settleWaitBubble')
    tail = stands.split('catch (e)')[1]
    assert "return 'live'" in tail
    assert 'forgetJob' not in tail


def test_the_number_of_a_living_turn_is_kept():
    """Only a turn the server says is over stops being remembered."""
    park = _fn('parkOrFail')
    assert "if (how === 'lost')" in park
    assert 'forgetJob()' in park.split("if (how === 'lost')")[1]
    assert 'turnParked(pending)' in park


def test_the_bubble_keeps_waiting_instead_of_saying_it_failed():
    parked = _fn('turnParked')
    assert 'turnWait = pending' in parked
    assert "t('turn_parked'" in parked
    assert "'turn_parked'" in _UI


def test_coming_back_picks_the_turn_up_again():
    join = _fn('rejoinTurn')
    assert 'turnJobId || storedJob()' in join
    assert "url: '/secretary/turn/tail'" in join


def test_it_lands_on_the_bubble_that_is_already_there():
    """A second one under it reads as the question asked twice."""
    join = _fn('rejoinTurn')
    assert 'turnWait && turnWait.isConnected' in join


def test_the_page_coming_to_the_front_is_what_sets_it_off():
    back = _JS.split("on(document, 'visibilitychange'")[1].split('});')[0]
    assert 'rejoinTurn()' in back
