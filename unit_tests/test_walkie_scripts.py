# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""Open-AI turns open the same cards the floating button does."""
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT / 'common'))

from utils.walkie_scripts import (  # noqa: E402
    catalog_block,
    offered_jobs,
    take_ask,
    take_open,
    with_what_was_said,
)

from _android import android, kotlin

_JS = (_ROOT / 'common' / 'static' / 'src' / 'app' / 'js' / 'app.js').read_text(
    encoding='utf-8',
)
_CTRL = (
    _ROOT / 'common' / 'controllers' / 'secretary.py'
).read_text(encoding='utf-8')
_PACK = (
    _ROOT / 'common' / 'ai' / 'contexts' / 'domain' / 'self_secretary'
    / 'self_secretary.xml'
).read_text(encoding='utf-8')
_JOB = (
    _ROOT / 'common' / 'models' / 'secretary_turn_job.py'
).read_text(encoding='utf-8')
_SHELL = (
    _ROOT / 'android' / 'app' / 'src' / 'main' / 'java' / 'com'
    / 'patanegra' / 'pns_secretary_app'
)
_MAIN = kotlin('MainActivity.kt')
_NOTES = kotlin('NativeNotes.kt')
_WATCH = kotlin('TurnWatchService.kt')


def test_the_catalog_is_the_kinds_already_offered():
    rows = [
        {'key': 'notice', 'label': 'Notice', 'make': True, 'edit': True, 'list': 'List'},
        {'key': 'opportunity', 'label': 'Opportunity', 'make': True, 'edit': False, 'list': ''},
        {'key': '', 'label': 'Ghost', 'make': True},
    ]
    block = catalog_block(rows)
    assert 'Walkie scripts:' in block
    assert 'closed until you do' in block
    assert '- notice Notice (add, edit)' in block
    assert '- opportunity Opportunity (add)' in block
    assert 'list' not in block
    assert 'Ghost' not in block
    jobs = offered_jobs(rows)
    assert jobs['notice'] == frozenset(('add', 'edit'))
    assert jobs['opportunity'] == frozenset(('add',))
    assert '' not in jobs
    assert catalog_block([]) == ''
    assert catalog_block(None) == ''


def test_a_key_that_is_not_offered_is_not_opened():
    allowed = {'notice': frozenset(('add', 'edit'))}
    text, spec = take_open(
        'On it.\n[[script:notice:add]]\n',
        allowed,
    )
    assert spec == {'key': 'notice', 'job': 'add'}
    assert '[[' not in text
    assert 'On it.' in text
    text, spec = take_open('[[script:ghost:add]]', allowed)
    assert spec is None
    assert '[[' not in text
    text, spec = take_open('[[script:notice:delete]]', allowed)
    assert spec is None
    text, spec = take_open('[[script:notice:edit]]', {'notice': frozenset(('add',))})
    assert spec is None
    text, spec = take_open('[[script: notice : create ]]', allowed)
    assert spec == {'key': 'notice', 'job': 'add'}
    text, spec = take_open('[[script:notice:update]]', allowed)
    assert spec == {'key': 'notice', 'job': 'edit'}


def test_a_list_marker_is_not_opened():
    """A listing stays in the reply. The filter card is the FAB's."""
    allowed = {'notice': frozenset(('add', 'edit'))}
    text, spec = take_open(
        'Here they are.\n[[script:notice:list]]\n',
        allowed,
    )
    assert spec is None
    assert '[[' not in text
    assert 'Here they are.' in text


def test_naming_a_kind_opens_the_add_card():
    """The engine often refuses the marker. The host still opens from the catalog."""
    rows = [
        {
            'key': 'notice',
            'label': 'Notice',
            'make': True,
            'edit': True,
            'list': 'Notices',
            'add_said': 'New notice',
            'edit_said': 'Edit notice',
        },
        {
            'key': 'opportunity',
            'label': 'Opportunity',
            'make': True,
            'edit': True,
            'list': 'Opportunities',
            'add_said': 'New opportunity',
            'edit_said': 'Edit opportunity',
        },
    ]
    said, spec = take_ask('I want to create a notice', rows)
    assert spec == {'key': 'notice', 'job': 'add'}
    assert said == 'New notice'
    said, spec = take_ask('Edit notice please', rows)
    assert spec == {'key': 'notice', 'job': 'edit'}
    assert said == 'Edit notice'
    said, spec = take_ask('Show me the notices', rows)
    assert spec is None
    said, spec = take_ask('Hello there', rows)
    assert spec is None
    said, spec = take_ask('notice and opportunity', rows)
    assert spec is None
    es = [
        {
            'key': 'notice',
            'label': 'Aviso',
            'make': True,
            'edit': True,
            'list': 'Avisos',
            'add_said': 'Nuevo aviso',
            'edit_said': 'Modificar aviso',
        },
    ]
    said, spec = take_ask('Quiero crear un aviso', es)
    assert spec == {'key': 'notice', 'job': 'add'}
    said, spec = take_ask('Modificar un aviso', es)
    assert spec == {'key': 'notice', 'job': 'edit'}


def test_the_pack_tells_the_engine_to_write_the_marker():
    assert '[[script:key:job]]' in _PACK
    assert 'Walkie scripts' in _PACK
    assert 'do not invent a key' in _PACK.lower() or 'Do not invent a key' in _PACK
    assert 'Safe Plan' in _PACK
    assert 'crm.lead' not in _PACK
    assert 'notice' not in _PACK.split('[[script:key:job]]')[1][:400].lower()
    walkie = _PACK.split('## Walkie scripts')[1].split('## ')[0]
    assert '``add`` and ``edit``' in walkie
    assert 'stays closed' in walkie.lower()
    assert 'already open' in walkie.lower()
    assert 'do **not** write a walkie-script' in walkie.lower()
    assert '``id`` and ``__model``' in walkie


def test_the_host_injects_the_catalog_and_forwards_the_card():
    turn = _CTRL.split('def _iter_turn')[1].split('def _session_for')[0]
    assert 'catalog_block' in turn
    assert 'offered_to' in turn
    assert 'take_open' in turn
    assert 'take_ask' in turn
    assert 'marks_sentence' in turn
    assert "'script': script" in turn
    assert 'script_json' in _JOB
    assert "'script': script" in _JOB.split('def done_payload')[1].split('def enqueue')[0]
    copy = _CTRL.split('def _copy_script')[1].split('def ')[0]
    assert "job not in ('add', 'edit')" in copy
    assert "'list'" not in copy


def test_the_phone_opens_add_and_edit_not_the_list_card():
    opened = _JS.split('async function openWalkieScript')[1].split('\n    function ')[0]
    assert 'draftKinds.find' in opened
    assert "job === 'list'" in opened
    assert 'openList(kind)' not in opened
    assert "job === 'edit'" in opened
    assert 'findDraft(kind)' in opened
    assert 'openDraft(kind.key)' in opened
    assert 'showPick' in _JS.split('function applyTurnResult')[1].split('async function settleWaitBubble')[0]
    applied = _JS.split('function applyTurnResult')[1].split('async function settleWaitBubble')[0]
    assert 'openWalkieScript(data.script)' in applied


def test_the_sentence_that_opens_a_card_goes_with_it():
    """Opened without it, the card asked again for what was just said."""
    said = 'Un aviso para ACME, el polipasto se atasca, pasado mañana'
    add = with_what_was_said({'key': 'notice', 'job': 'add'}, said)
    assert add == {'key': 'notice', 'job': 'add', 'said': said}
    # A change looks the record up first.
    edit = with_what_was_said({'key': 'notice', 'job': 'edit'}, said)
    assert edit == {'key': 'notice', 'job': 'edit'}
    assert with_what_was_said(None, said) is None
    assert with_what_was_said({'key': 'notice', 'job': 'list'}, said) is None
    # Through the turn, the stored job and the stream.
    assert 'with_what_was_said(script, heard)' in _CTRL
    assert "raw.get('said')" in _CTRL.split('def _copy_script')[1].split('\ndef ')[0]
    assert 'with_what_was_said(raw' in _JOB
    opened = _JS.split('async function openWalkieScript')[1].split('\n    function ')[0]
    assert 'said: spec.said }, true)' in opened
    assert 'draft.touched' in opened


def test_an_app_left_open_asks_for_a_new_version_when_it_comes_back():
    back = _JS.split("on(document, 'visibilitychange'")[1].split("on(window, 'pagehide'")[0]
    assert 'checkAppUpdate();' in back


@android
def test_a_ready_list_does_not_say_it_is_waiting():
    """The card is the wait. A second sentence on top of it was noise."""
    show = _JS.split('function showList(')[1].split('\n    function listTells')[0]
    assert 'maybeNoteListReady' not in show
    assert 'noteDraftReady' not in _JS
    tells = _JS.split('function listTells')[1].split('\n    function ')[0]
    assert "t('draft_list_ready'" not in tells
    assert 'speak(' not in tells
    assert "t('draft_list_ready'" not in _WATCH
    assert 'R.string.draft_list_ready' not in _WATCH.split('state.listing &&')[1].split('Thread.sleep')[0]
    assert 'NativeNotes' in _MAIN
    assert 'fun notesTitle' in _MAIN
    assert 'fun tellAway' in _MAIN
    assert 'fun tell(' in _NOTES
    assert 'fun draftReady' not in _NOTES
    assert 'fun setCue' in _NOTES
    assert 'fun playCue' in _NOTES
    posted = _NOTES.split('fun tell(')[1].split('companion object')[0]
    assert 'tellAway(said, play)' in posted
    assert 'Notes.draftMoved' not in posted
    # Visible (STARTED) = present. A permission sheet only pauses — not away.
    assert 'markPresent()' in _MAIN.split('override fun onStart()')[1].split(
        'override fun onResume()',
    )[0]
    assert 'markPresent()' in _MAIN.split('override fun onResume()')[1].split(
        'override fun onPause()',
    )[0]
    pause = _MAIN.split('override fun onPause()')[1].split('override fun onStop()')[0]
    assert 'markAway()' not in pause.split('if (screenOff())')[0]
    assert 'tellWhenTurnEnds()' in pause.split('if (screenOff())')[1]
    stop = _MAIN.split('override fun onStop()')[1].split('private fun screenOff')[0]
    assert 'pickingPhoto()' in stop
    assert 'markAway()' in stop
    assert 'tellWhenTurnEnds()' in stop
    assert 'fun pickingPhoto()' in _MAIN
    assert 'Notes.shadeFits' in _MAIN.split('fun tellAway(')[1].split(
        'private val askMicForPage',
    )[0]
    notes = (
        _ROOT / 'android' / 'app' / 'src' / 'main' / 'java' / 'com'
        / 'patanegra' / 'pns_secretary_app' / 'Notes.kt'
    ).read_text(encoding='utf-8')
    assert 'fun shadeFits' in notes
    assert 'if (!shadeFits(context)) return' in notes.split('fun tell(')[1].split(
        'fun keepCue',
    )[0]
    assert 'fun tellPageIfLooking' in _MAIN
    assert '__secretaryLooking' in _MAIN
    assert 'LOOKING_JS' in _MAIN