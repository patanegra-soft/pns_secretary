# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2025-2026 Patanegra Soft <https://patanegra.com>
"""Walkie clip helpers. The driver transcribes; this module only cleans the text.

Chrome Android plays a system earcon on every SpeechRecognition start/stop.
The phone records one clip instead.
"""

import base64

MAX_AUDIO_BYTES = 8 * 1024 * 1024
# Whisper reads about 224 tokens of prompt and drops the rest.
STT_PROMPT_CHARS = 640
# Whisper's own gates (openai/whisper decoding defaults). A segment past
# any of these is the model guessing, not something it heard.
NO_SPEECH_MAX = 0.6
LOGPROB_MIN = -1.0
COMPRESSION_MAX = 2.4
# A short note does not say the same sentence three times. A loop does.
LOOP_TIMES = 3


def audio_filename(mime):
    kind = (mime or '').split(';', 1)[0].strip().lower()
    if kind == 'audio/mp4':
        return 'audio.mp4'
    if kind == 'audio/ogg':
        return 'audio.ogg'
    if kind == 'audio/mpeg':
        return 'audio.mp3'
    if kind in ('audio/wav', 'audio/x-wav'):
        return 'audio.wav'
    return 'audio.webm'


def decode_audio_b64(raw):
    if not isinstance(raw, str) or not raw.strip():
        return b''
    try:
        data = base64.b64decode(raw)
    except (TypeError, ValueError):
        return b''
    return data


def speech_prompt(parts, limit=STT_PROMPT_CHARS):
    """Words the speaker is likely to use, for the transcriber to lean on.

    A list, not running text: a chat transcriber copies a sentence, much less
    a list of names. A provider reads only the tail, so the nearest names go
    last and whole names fall off the front. Nothing is made up here: the
    caller brings what is already on screen.
    """
    pieces = []
    for part in parts or ():
        text = ' '.join((part or '').split())
        if text and text not in pieces:
            pieces.append(text)
    kept = []
    size = 0
    for text in reversed(pieces):
        grown = size + len(text) + (2 if kept else 0)
        if grown > limit:
            break
        kept.insert(0, text)
        size = grown
    return ', '.join(kept)


def _segment_is_guess(seg):
    """True when Whisper's own numbers say this span was not speech."""
    if not isinstance(seg, dict):
        return True
    no_speech = seg.get('no_speech_prob')
    if isinstance(no_speech, (int, float)) and no_speech > NO_SPEECH_MAX:
        return True
    logprob = seg.get('avg_logprob')
    if isinstance(logprob, (int, float)) and logprob < LOGPROB_MIN:
        return True
    ratio = seg.get('compression_ratio')
    if isinstance(ratio, (int, float)) and ratio > COMPRESSION_MAX:
        return True
    return False


def _pieces(text):
    raw = (text or '').replace('\r', '\n')
    parts = []
    for chunk in raw.replace('!', '.').replace('?', '.').split('.'):
        for line in chunk.split('\n'):
            bit = ' '.join(line.split())
            if bit:
                parts.append(bit)
    return parts


def without_loops(text):
    """Drop a sentence that comes back again and again."""
    parts = _pieces(text)
    if not parts:
        return ''
    counts = {}
    for part in parts:
        key = part.casefold()
        counts[key] = counts.get(key, 0) + 1
    kept = [
        part for part in parts
        if counts[part.casefold()] < LOOP_TIMES
    ]
    return '. '.join(kept).strip()


def keep_spoken(body):
    """Text Whisper is willing to stand behind. Silence stays empty."""
    if not isinstance(body, dict):
        return ''
    segments = body.get('segments')
    if isinstance(segments, list) and segments:
        parts = []
        for seg in segments:
            if _segment_is_guess(seg):
                continue
            said = seg.get('text') if isinstance(seg, dict) else ''
            if isinstance(said, str) and said.strip():
                parts.append(said.strip())
        return without_loops(' '.join(parts))
    text = body.get('text') if isinstance(body.get('text'), str) else ''
    return without_loops(text)

