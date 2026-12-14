# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
from pathlib import Path
import sys

_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT / 'common'))

from utils.stt import (  # noqa: E402
    STT_PROMPT_CHARS,
    audio_filename,
    decode_audio_b64,
    speech_prompt,
)


def test_audio_filename_from_mime():
    assert audio_filename('audio/webm;codecs=opus') == 'audio.webm'
    assert audio_filename('audio/mp4') == 'audio.mp4'
    assert audio_filename('audio/ogg') == 'audio.ogg'
    assert audio_filename('audio/wav') == 'audio.wav'
    assert audio_filename('') == 'audio.webm'


def test_speech_prompt_is_a_list_that_keeps_the_newest_names_whole():
    assert speech_prompt([]) == ''
    assert speech_prompt(['Odoo 14', 'Odoo 14', '  Carrier   SA ']) == (
        'Odoo 14, Carrier SA'
    )
    long = speech_prompt(['name %d' % i for i in range(400)])
    assert len(long) <= STT_PROMPT_CHARS
    assert long.endswith('name 399')
    assert all(p.startswith('name ') for p in long.split(', '))


def test_decode_audio_b64_empty_on_junk():
    assert decode_audio_b64('') == b''
    assert decode_audio_b64(None) == b''
    assert decode_audio_b64('YQ==') == b'a'


def test_a_guess_on_silence_is_dropped():
    from utils.stt import keep_spoken
    body = {
        'text': 'ignored when segments exist',
        'segments': [
            {
                'text': ' Este coche consume como un tanque.',
                'no_speech_prob': 0.05,
                'avg_logprob': -0.2,
                'compression_ratio': 1.1,
            },
            {
                'text': ' Subtítulos realizados por la comunidad.',
                'no_speech_prob': 0.9,
                'avg_logprob': -0.3,
                'compression_ratio': 1.2,
            },
        ],
    }
    assert keep_spoken(body) == 'Este coche consume como un tanque'


def test_a_sentence_said_three_times_is_a_loop():
    from utils.stt import keep_spoken
    credit = 'Subtítulos realizados por la comunidad.'
    body = {'text': 'Hola. ' + ' '.join([credit] * 4)}
    assert keep_spoken(body) == 'Hola'


def test_voice_asks_the_driver_and_names_no_vendor():
    stt = (_ROOT / 'common' / 'utils' / 'stt.py').read_text(encoding='utf-8')
    door = (
        _ROOT / 'common' / 'controllers' / 'secretary.py'
    ).read_text(encoding='utf-8')
    assert 'openrouter' not in stt.lower()
    assert 'openrouter' not in door.lower()
    assert 'transcriptions_url' not in door
    hear = door.split('def _hear_clip')[1].split('def _meter_transcribe')[0]
    assert 'get_llm_driver' in hear
    assert '.transcribe(' in hear
    assert 'stt_support' in hear
    walk = door.split('def transcribe')[1].split('def _keep_what_was_written')[0]
    assert "need='audio'" in walk
    # An error from the first Audio row is a skip, not the end of the clip.
    assert "if heard.get('error'):" in walk
    assert 'last_fail' in walk
    chain = door.split('def _iter_secretary_providers')[1].split(
        'def _provider_id_for_turn',
    )[0]
    assert 'need=need' in chain


def test_transcribe_is_metered_like_a_photo():
    door = (
        _ROOT / 'common' / 'controllers' / 'secretary.py'
    ).read_text(encoding='utf-8')
    body = door.split('def transcribe')[1].split('def _keep_what_was_written')[0]
    assert 'def _meter_transcribe' in door
    assert '_meter_transcribe(' in body
    assert "endpoint='transcribe'" in door.split('def _meter_transcribe')[1].split('def _log_door')[0]
    assert 'require_usage' not in body
    assert "summary='Transcribed'" not in body
