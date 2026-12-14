# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
from pathlib import Path
import sys

_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT / 'common'))

from utils.speakable import speakable_text  # noqa: E402


def test_speakable_drops_chrome():
    raw = (
        "🛑 Juan Pérez called → "
        "Acme **"
    )
    out = speakable_text(raw)
    assert 'Juan Pérez' in out
    assert 'Acme' in out
    assert '🛑' not in out
    assert '→' not in out
    assert '**' not in out
    assert speakable_text('') == ''
    assert speakable_text(None) == ''


def test_speakable_drops_code_tokens_not_split_into_words():
    raw = (
        "🛑 Agent 'pns_secretary' has no provider (OpenAI) → "
        "Configure Agent :-) **"
    )
    out = speakable_text(raw)
    assert 'pns_secretary' not in out
    assert 'pns secretary' not in out
    assert 'OpenAI' in out
    assert 'Configure Agent' in out
    src = _ROOT.joinpath('common', 'utils', 'speakable.py').read_text(
        encoding='utf-8',
    )
    assert 'frozenset(' not in src
    assert 'proveedor' not in src
    assert 'blacklist' not in src


def test_speakable_drops_table_keeps_prose_and_caption():
    raw = (
        '<table><caption>Visits this week</caption>'
        '<tr><th>display_name</th><th>partner_id</th>'
        '<th>email</th></tr>'
        '<tr><td>Acme [ Juan Pérez ]</td><td>42</td>'
        '<td>juan@acme.com</td></tr></table>'
        ' res.partner customer_rank 3 https://example.com/x\n'
        'María López called Acme SL on 12/03/2024.'
    )
    out = speakable_text(raw)
    assert 'Visits this week' in out
    assert 'María López' in out
    assert 'Acme SL' in out
    assert '12/03/2024' in out
    assert 'Juan Pérez' not in out
    assert 'juan@acme.com' not in out
    assert '42' not in out
    assert 'partner' not in out.lower()
    assert 'display' not in out.lower()
    assert 'customer' not in out.lower()
    assert 'res.partner' not in out
    assert 'example.com' not in out
    assert 'Found' not in out
    assert 'resultado' not in out.lower()


def test_speakable_leaves_the_card_detail_on_screen():
    """Read out loud the bullets are a string of labels, some with no value."""
    raw = (
        'Hecho. La operación se completó.\n'
        '- Creado: **AVERIA MANDO PUENTE GRUA** (Lead/Opportunity)\n'
        '  - Nº serie: Aviso/2026/1354\n'
        '  - Cliente: HOTEL ACME\n'
    )
    out = speakable_text(raw)
    assert 'AVERIA MANDO PUENTE GRUA' in out
    assert 'Nº serie' not in out
    assert 'HOTEL ACME' not in out
    # The bullet mark is punctuation, not a word to say.
    assert '- Creado' not in out
    assert 'Creado' in out


def test_speakable_drops_markdown_table_keeps_footnote():
    raw = (
        'Two people this week.\n'
        '| name | date |\n'
        '| --- | --- |\n'
        '| Juan Pérez | 12/03/2024 |\n'
        'María López called afterwards.'
    )
    out = speakable_text(raw)
    assert 'Two people this week' in out
    assert 'María López' in out
    assert 'Juan Pérez' not in out
    assert '12/03/2024' not in out


def test_speakable_table_only_is_silent():
    raw = (
        '<table><tr><th>name</th></tr>'
        '<tr><td>Juan Pérez</td></tr></table>'
    )
    assert speakable_text(raw) == ''


def test_speakable_keeps_prose_with_date_does_not_invent():
    raw = 'Juan Pérez visited Acme SL on 12/03/2024.'
    out = speakable_text(raw)
    assert 'Juan Pérez' in out
    assert 'Acme SL' in out
    assert '12/03/2024' in out
    for token in out.replace('.', ' ').split():
        core = token.strip(',;')
        if core:
            assert core in raw


def test_speakable_drops_id_sentence_without_human_fact():
    raw = 'The partner_id 15 of res.partner has customer_rank 3.'
    out = speakable_text(raw)
    assert 'partner' not in out.lower()
    assert 'customer' not in out.lower()
    assert 'res.partner' not in out


def test_door_sends_reply_speak_and_does_not_store_engine_errors():
    ctrl = (
        _ROOT / 'common' / 'controllers' / 'secretary.py'
    ).read_text(encoding='utf-8')
    js = (
        _ROOT / 'common' / 'static' / 'src' / 'app' / 'js' / 'app.js'
    ).read_text(encoding='utf-8')
    job = (
        _ROOT / 'common' / 'models' / 'secretary_turn_job.py'
    ).read_text(encoding='utf-8')
    assert 'reply_speak' in ctrl
    assert 'speakable_text' in job
    assert 'screen_html' in job
    assert '_plain(error or acc)' not in ctrl
    assert "ev == 'error'" in ctrl
    assert 'append_assistant' in job
    assert job.index('if failed:') < job.index('append_assistant')
    assert job.index('speakable_text(answer)') < job.index('screen_html(answer)')
    assert "speak(spoken)" in js
    assert 'data.reply_speak' in js
    assert 'speak(reply)' not in js
    assert "speak(spoken || reply)" not in js
    assert "'reply': reply" in ctrl
    assert "'reply_speak': speak" in ctrl or "'reply_speak': spoken" in ctrl
    assert 'function paintHtml' in js
    assert 'function spokenFromRow' in js
    assert "row.speak" in js
    assert 'fillBubble(pending, reply, true)' in js
    sess = (
        _ROOT / 'common' / 'models' / 'secretary_session.py'
    ).read_text(encoding='utf-8')
    assert 'compact_history_for_llm' in sess
    assert 'speak=None' in sess
    assert 'def append_assistant' in sess
