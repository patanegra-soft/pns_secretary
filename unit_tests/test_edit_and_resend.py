# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""What the noise misheard can be typed, because no volume fixes a name."""
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_JS = (
    _ROOT / 'common' / 'static' / 'src' / 'app' / 'js' / 'app.js'
).read_text(encoding='utf-8')
_CSS = (
    _ROOT / 'common' / 'static' / 'src' / 'app' / 'css' / 'app.css'
).read_text(encoding='utf-8')
_LABELS = (
    _ROOT / 'common' / 'utils' / 'pwa_ui.py'
).read_text(encoding='utf-8')


def test_every_sentence_of_mine_carries_a_pencil():
    """Two questions back is where the odd name usually is."""
    assert 'function paintSaid' in _JS
    bubble = _JS.split('function addBubble')[1].split('\n    function ')[0]
    assert "else if (role === 'user') paintSaid(li, body);" in bubble
    said = _JS.split('function paintSaid')[1].split('\n    function ')[0]
    assert "pencil.className = 'bubble-edit'" in said
    assert "t('edit_said', 'Edit what I said')" in said
    assert 'showEdit(said.textContent' in said


def test_the_card_sends_a_new_sentence_and_leaves_the_thread_alone():
    """Rewriting the bubble would leave screen and server telling it apart."""
    edit = _JS.split('function showEdit')[1].split('\n    function ')[0]
    assert "t('edit_send', 'Edit and send')" in edit
    assert "t('send', 'Send')" in edit
    assert "t('cancel', 'Cancel')" in edit
    assert 'offerTurn(next)' in edit
    assert "showFloat(box, 'edit')" in edit
    assert 'area.focus()' in edit
    # A message goes out on the right, under the thumb, as in any chat.
    assert edit.index('appendChild(no)') < edit.index('appendChild(send)')


def test_sending_a_fix_mid_thought_drops_the_turn_that_misheard_me():
    """Queueing it would answer the question I just took back."""
    edit = _JS.split('function showEdit')[1].split('\n    function ')[0]
    assert 'if (turnBusy || turnAbort) replaceTurn(next);' in edit
    swap = _JS.split('async function replaceTurn')[1].split('\n    function ')[0]
    assert (
        "await postJson('/secretary/turn/cancel', { job_id: turnJobId })" in swap
    )
    assert 'abortTurnNow()' in swap
    # The new question waits for the old one to let go of the wait bubble.
    assert 'await flight' in swap
    assert 'offerTurn(text, true)' in swap
    assert 'turnFlight = sendTurn(payload, replaced)' in _JS


def test_the_turn_i_just_dropped_does_not_answer_my_next_sentence():
    """The server hands back the live turn, so a dropped one must not be it."""
    job = (
        _ROOT / 'common' / 'models' / 'secretary_turn_job.py'
    ).read_text(encoding='utf-8')
    live = job.split('def _live_domain')[1].split('\n    @api.model')[0]
    assert "('cancel_requested', '=', False)" in live
    for name in ('live_for_user', 'live_for_session'):
        body = job.split('def %s' % name)[1].split('\n    @api.model')[0]
        assert 'self._live_domain()' in body
        assert "('state', 'in', list(_LIVE))" not in body


def test_a_tap_beside_the_card_does_not_throw_the_text_away():
    back = _JS.split("on(els.floatBackdrop, 'click'")[1].split('});')[0]
    assert "'edit'" not in back


def test_the_keyboard_does_not_sit_on_top_of_the_card():
    assert 'function fitKeyboard' in _JS
    fit = _JS.split('function fitKeyboard')[1].split('\n    function ')[0]
    assert 'window.visualViewport' in fit
    assert "getAttribute('data-mode') === 'edit'" in fit
    assert "style.height = Math.round(vv.height) + 'px'" in fit
    assert "on(window.visualViewport, 'resize', fitKeyboard)" in _JS
    hide = _JS.split('function hideFloat')[1].split('\n    function ')[0]
    assert "style.height = ''" in hide
    assert '.float-layer[data-mode="edit"]' in _CSS
    # Below 16px Android zooms the page in the moment the field takes focus.
    assert 'font-size: 16px' in _CSS.split('.edit-text')[1]


def test_the_sentence_gets_every_line_the_keyboard_leaves_free():
    """A four-line box inside an empty screen is no place to fix a name."""
    layer = _CSS.split('.float-layer[data-mode="edit"] {')[1].split('}')[0]
    assert 'align-items: stretch' in layer
    card = _CSS.split(
        '.float-layer[data-mode="edit"] .float-card {',
    )[1].split('}')[0]
    for rule in ('flex-direction: column', 'max-height: none', 'min-height: 0'):
        assert rule in card
    box = _CSS.split('.edit-box {')[1].split('}')[0]
    assert 'flex: 1 1 auto' in box
    field = _CSS.split('.edit-text {')[1].split('}')[0]
    assert 'flex: 1 1 auto' in field
    # The floor where the card cannot grow, twice the four lines it had.
    assert 'min-height: 192px' in field


def test_the_pencil_is_small_but_the_target_is_a_finger():
    rule = _CSS.split('.bubble-edit {')[1].split('}')[0]
    assert 'min-width: 40px' in rule
    assert 'min-height: 40px' in rule


def test_the_three_words_are_english_in_the_source_and_spanish_in_the_po():
    for key, src in (
        ('edit_said', 'Edit what I said'),
        ('edit_send', 'Edit and send'),
        ('send', 'Send'),
    ):
        assert "'%s': '%s'" % (key, src) in _LABELS
        assert "_('%s')" % src in _LABELS
    for stack, name in (('owl1', 'es.po'), ('owl2', 'es.po')):
        po = (
            _ROOT / 'stacks' / stack / 'pns_secretary' / 'i18n' / name
        ).read_text(encoding='utf-8')
        assert 'msgid "Edit what I said"' in po
        assert 'msgstr "Editar lo que dije"' in po
        assert 'msgid "Edit and send"' in po
        assert 'msgstr "Editar y enviar"' in po
        assert 'msgid "Send"\nmsgstr "Enviar"' in po
