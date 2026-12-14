# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2025-2026 Patanegra Soft <https://patanegra.com>
"""Screen reply → spoken line.

The phone gets a human extract from the same source the screen shows:
people, companies, dates and other readable facts. Tables stay on screen
(cells are not spoken). A caption in the source is prose and may be said.
Code-shaped tokens (snake_case, dotted models, URLs, file names) stay on
screen. Words are never invented; leftover-only glue after a drop is
discarded.
"""

import re

_TAG_RE = re.compile(r'<[^>]+>')
_TABLE_RE = re.compile(r'<table\b.*?</table>', re.I | re.S)
_CAPTION_RE = re.compile(r'<caption\b[^>]*>(.*?)</caption>', re.I | re.S)
_MD_PIPE_ROW_RE = re.compile(r'^\s*\|.+\|\s*$')
_MD_PIPE_SEP_RE = re.compile(
    r'^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)+\|?\s*$',
)
_MD_RE = re.compile(r'[*`#]+')
_MD_DETAIL_RE = re.compile(r'^[ \t]{2,}[-*]\s')
_MD_TOP_BULLET_RE = re.compile(r'^[-*]\s+')
_ARROW_RE = re.compile(r'(?:→|←|⇒|⇐|->|<-|—|–)+')
_DECOR_RE = re.compile(r'[\[\]{}<>|•·\\]+')
_EMOJI_RE = re.compile(
    '['
    '\U0001F300-\U0001F9FF'
    '\U0001FA00-\U0001FAFF'
    '\U00002600-\U000026FF'
    '\U00002700-\U000027BF'
    '\U0000FE00-\U0000FE0F'
    '\U0001F1E6-\U0001F1FF'
    ']+',
)
_EMOTICON_RE = re.compile(r'(?:[:;=8]-?[)(/\\DpP]|<3)')
_PUNCT_RUN_RE = re.compile(r'([!?.,;:])\1+')
_WS_RE = re.compile(r'\s+')
_URL_RE = re.compile(r'(?:https?://|www\.)\S+', re.I)
_IMAGE_TOKEN_RE = re.compile(
    r'data:image/[a-z0-9.+-]+;base64,[A-Za-z0-9+/=\s]+|/web/image/\S+',
    re.I,
)
_WIN_PATH_RE = re.compile(r'[A-Za-z]:\\[^\s]+')
_SENT_RE = re.compile(r'(?<=[.!?])\s+|\n+')
_HANG_PUNCT_RE = re.compile(r'\s+([,.;:!?])')
_EMPTY_COMMA_RE = re.compile(r'(?:,\s*){2,}')

_SNAKE_RE = re.compile(r'^[A-Za-z][A-Za-z0-9]*(_[A-Za-z0-9]+)+$')
_DOTTED_MODEL_RE = re.compile(r'^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+$')
_PNS_RE = re.compile(r'^pns_[A-Za-z0-9_]+$', re.I)
_CSS_RE = re.compile(r'^o_[A-Za-z0-9_]+$')
_DUNDER_RE = re.compile(r'^__[A-Za-z0-9_]+__$')
_CAMEL_RE = re.compile(r'^[a-z]+[A-Z][A-Za-z0-9]*$')
_VERSION_RE = re.compile(r'^\d+\.\d+\.\d+[\w.-]*$')
_FILE_RE = re.compile(
    r'^[A-Za-z0-9_.-]+\.(py|xml|js|json|csv|xlsx|xls|pdf|po|md)$',
    re.I,
)
_SLUG_SLASH_RE = re.compile(r'^[A-Za-z0-9.-]+/[A-Za-z0-9./_-]+$')
_HEX_RE = re.compile(r'^[0-9a-f]{8,}$', re.I)
_DATE_RE = re.compile(r'^\d{1,4}[-/.]\d{1,2}[-/.]\d{1,4}$')
_EMAIL_RE = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')
_PHONE_RE = re.compile(
    r'^\+\d[\d.\-]{5,}$|^\d{2,4}[.\-]\d{2,4}[.\-]\d{2,4}$',
)
_MONEY_RE = re.compile(
    r'^(?:[€$£]\s*)\d+(?:[.,]\d{3})*(?:[.,]\d{1,2})?$|'
    r'^\d+(?:[.,]\d{3})+(?:[.,]\d{1,2})?\s*[€$£]?$|'
    r'^\d+[.,]\d{2}\s*[€$£]$|'
    r'^\d+\s*[€$£]$',
)
_YEAR_RE = re.compile(r'^(?:19|20)\d{2}$')
_SLASH_CMD_RE = re.compile(r'^/[A-Za-z][A-Za-z0-9_-]*$')

_MAX_CHARS = 800


def speakable_text(text):
    """Human facts from a screen reply. Empty in, empty out. No invented words."""
    if not isinstance(text, str) or not text.strip():
        return ''
    captions = _table_captions(text)
    rest = _TABLE_RE.sub(' ', text)
    rest = _drop_md_tables(rest)
    rest = _drop_md_detail(rest)
    rest = _URL_RE.sub(' ', rest)
    rest = _IMAGE_TOKEN_RE.sub(' ', rest)
    rest = _WIN_PATH_RE.sub(' ', rest)
    rest = _strip_chrome(rest)
    parts = list(captions)
    parts.extend(_human_sentences(rest))
    out = _WS_RE.sub(' ', ' '.join(parts)).strip()
    out = _EMPTY_COMMA_RE.sub(', ', out)
    out = _HANG_PUNCT_RE.sub(r'\1', out)
    out = out.strip(' ,;:')
    return _cap(out)


def _table_captions(html):
    bits = []
    for inner in _CAPTION_RE.findall(html):
        bits.extend(_human_sentences(_strip_chrome(inner)))
    return bits


def _drop_md_tables(text):
    lines = text.splitlines()
    out = []
    i = 0
    while i < len(lines):
        nxt = lines[i + 1] if i + 1 < len(lines) else ''
        if _MD_PIPE_ROW_RE.match(lines[i]) and _MD_PIPE_SEP_RE.match(nxt):
            i += 2
            while i < len(lines) and _MD_PIPE_ROW_RE.match(lines[i]):
                i += 1
            continue
        out.append(lines[i])
        i += 1
    return '\n'.join(out)


def _drop_md_detail(text):
    """An indented bullet is a card for the eyes.

    Said out loud it becomes a string of labels, and any field whose value
    stayed on screen leaves its label dangling. The ear gets the line the
    detail hangs from, without the bullet mark.
    """
    out = []
    for line in text.splitlines():
        if _MD_DETAIL_RE.match(line):
            continue
        out.append(_MD_TOP_BULLET_RE.sub('', line, count=1))
    return '\n'.join(out)


def _human_sentences(text):
    kept = []
    for raw in _SENT_RE.split(text):
        raw = raw.strip()
        if not raw:
            continue
        dropped = []
        kept_tokens = _filter_tokens(raw, dropped)
        if not kept_tokens:
            continue
        line = _join_tokens(kept_tokens)
        if dropped:
            if not _sentence_has_fact(line):
                continue
        else:
            if not _has_letter(line):
                continue
        kept.append(line if line.endswith(('.', '!', '?')) else line)
    return kept


def _filter_tokens(text, dropped):
    kept = []
    for tok in text.split():
        core = tok.strip('.,;:!?«»"\'()')
        if not core:
            continue
        if _is_code_token(core):
            dropped.append(core)
            continue
        kept.append(tok)
    return kept


def _join_tokens(tokens):
    line = _WS_RE.sub(' ', ' '.join(tokens)).strip()
    line = _EMPTY_COMMA_RE.sub(', ', line)
    return _HANG_PUNCT_RE.sub(r'\1', line).strip(' ,;')


def _strip_chrome(text):
    out = _TAG_RE.sub(' ', text)
    out = _EMOJI_RE.sub(' ', out)
    out = _EMOTICON_RE.sub(' ', out)
    out = _MD_RE.sub('', out)
    out = _ARROW_RE.sub('. ', out)
    out = out.replace('(', ' ').replace(')', ' ')
    out = _DECOR_RE.sub(' ', out)
    out = _PUNCT_RUN_RE.sub(r'\1', out)
    return _WS_RE.sub(' ', out).strip()


def _is_code_token(tok):
    if _DATE_RE.match(tok) or _EMAIL_RE.match(tok):
        return False
    if _SNAKE_RE.match(tok) or _DOTTED_MODEL_RE.match(tok):
        return True
    if _PNS_RE.match(tok) or _CSS_RE.match(tok) or _DUNDER_RE.match(tok):
        return True
    if _CAMEL_RE.match(tok) or _VERSION_RE.match(tok) or _FILE_RE.match(tok):
        return True
    if _SLUG_SLASH_RE.match(tok) or _HEX_RE.match(tok):
        return True
    if _SLASH_CMD_RE.match(tok):
        return True
    if '_' in tok:
        return True
    return False


def _sentence_has_fact(line):
    tokens = [
        tok.strip('.,;:!?«»"\'()')
        for tok in line.split()
        if tok.strip('.,;:!?«»"\'()')
    ]
    titles = 0
    for i, tok in enumerate(tokens):
        if _is_human_fact(tok, allow_leading_title=(i > 0)):
            return True
        if tok[:1].isupper() and any(c.isalpha() for c in tok):
            titles += 1
    return titles >= 2


def _is_human_fact(tok, allow_leading_title=True):
    if not tok:
        return False
    if _DATE_RE.match(tok) or _EMAIL_RE.match(tok) or _PHONE_RE.match(tok):
        return True
    if _MONEY_RE.match(tok) or _YEAR_RE.match(tok):
        return True
    letters = [c for c in tok if c.isalpha()]
    if any(c.isupper() for c in tok[1:]):
        return True
    if not allow_leading_title:
        return False
    return tok[0].isupper() and len(letters) >= 4


def _has_letter(text):
    return any(c.isalpha() for c in text)


def _cap(text):
    if len(text) <= _MAX_CHARS:
        return text
    cut = text[:_MAX_CHARS]
    stop = max(cut.rfind('. '), cut.rfind('! '), cut.rfind('? '))
    if stop >= 200:
        return cut[: stop + 1].strip()
    sp = cut.rfind(' ')
    if sp >= 200:
        return cut[:sp].rstrip(' ,;:')
    return cut.rstrip(' ,;:')
