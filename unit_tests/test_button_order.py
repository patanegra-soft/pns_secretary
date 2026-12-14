# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""One app, one gesture: what decides sits on the right, under the thumb."""
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_APP = _ROOT / 'common' / 'static' / 'src' / 'app'
_JS = (_APP / 'js' / 'app.js').read_text(encoding='utf-8')
_HTML = (_APP / 'index.html').read_text(encoding='utf-8')


def _body(name):
    return _JS.split(name)[1].split('\n    function ')[0]


def test_every_card_puts_the_deciding_button_last():
    """Two orders in the same app teach a thumb to be wrong half the time."""
    for name, leaves, decides in (
        ('function showEdit', 'appendChild(no)', 'appendChild(send)'),
        ('function cancelTurn', 'appendChild(no)', 'appendChild(yes)'),
        ('function askCancelMarked', 'appendChild(no)', 'appendChild(yes)'),
        ('function askDeleteSession', 'appendChild(no)', 'appendChild(yes)'),
    ):
        card = _body(name)
        assert card.index(leaves) < card.index(decides), name


def test_the_inbox_is_cancel_then_accept():
    """Share and copy are gone. Cancel sits left and asks before it rejects."""
    box = _body('function showInbox')
    assert "t('share'" not in box
    assert "t('copy_json'" not in box
    assert box.index('actions.appendChild(cancel)') < box.index(
        'actions.appendChild(accept)',
    )
    pressed = box.split("cancel.addEventListener")[1]
    assert 'askCancelMarked(state)' in pressed


def test_yes_reject_keeps_the_cards_the_dialog_just_covered():
    """The dialog replaces the list, so reading the ticks then finds none."""
    ask = _body('function askCancelMarked')
    assert ask.index('inboxChecked()') < ask.index('showFloat')
    yes = ask.split("yes.addEventListener")[1]
    assert "resolveMarked('cancel', state, cards)" in yes
    marked = _JS.split('async function resolveMarked')[1].split('\n    /**')[0]
    assert 'preset || inboxChecked()' in marked


def test_the_drawer_asks_for_the_same_gesture_as_the_cards():
    drawer = _HTML.split('class="drawer-actions"')[1].split('</div>')[0]
    assert drawer.index('btn-cancel-key') < drawer.index('btn-accept-drawer')
    pin = _HTML.split('id="pin-card"')[1].split('</section>')[0]
    assert pin.index('btn-cancel-pin') < pin.index('btn-accept-key')
