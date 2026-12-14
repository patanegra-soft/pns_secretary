# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""What a photo reader said, for any kind of capture.

The facts are one JSON object. The model may break it across lines, wrap
it in a fence, or run out of budget halfway. All three are the same object.
"""
import functools
import json
import re
import unicodedata
from datetime import datetime
from types import MappingProxyType

_KNOWLEDGE = re.compile(r'<domain_knowledge>(.*?)</domain_knowledge>', re.DOTALL)


def context_body(content):
    """The ``<domain_knowledge>`` of a context. Empty when there is none."""
    found = _KNOWLEDGE.search(content or '')
    return (found.group(1) if found else '').strip()


def bare_json(text):
    """Drop a leading fence. The object may still be cut off."""
    raw = text or ''
    lines = raw.splitlines()
    if lines and lines[0].strip().startswith('```'):
        raw = '\n'.join(lines[1:])
    return raw


def object_cut_off(text):
    """True when a `{` is there and does not parse."""
    raw = bare_json(text)
    start = raw.find('{')
    if start < 0:
        return False
    try:
        parsed, _end = json.JSONDecoder().raw_decode(raw[start:])
    except (ValueError, TypeError):
        return True
    return not isinstance(parsed, dict)


def _salvage_truncated_object(blob):
    """The pairs that already closed. An unfinished key or value is dropped."""
    text = (blob or '').lstrip()
    if not text.startswith('{'):
        return None
    stack = [('obj', 'key')]
    last = '{'
    last_stack = list(stack)
    in_str = False
    esc = False
    i = 1
    n = len(text)

    def _mark():
        nonlocal last, last_stack
        last = text[:i]
        last_stack = list(stack)

    def _close(prefix, frames):
        out = prefix.rstrip()
        if out.endswith(','):
            out = out[:-1].rstrip()
        closers = []
        for ctx, _exp in frames:
            closers.append('}' if ctx == 'obj' else ']')
        try:
            data = json.loads(out + ''.join(reversed(closers)))
        except ValueError:
            return None
        return data if isinstance(data, dict) else None

    while i < n:
        ch = text[i]
        if in_str:
            if esc:
                esc = False
            elif ch == '\\':
                esc = True
            elif ch == '"':
                in_str = False
                ctx, exp = stack[-1]
                if ctx == 'obj' and exp == 'key':
                    stack[-1] = ('obj', 'colon')
                else:
                    stack[-1] = (ctx, 'comma')
                    i += 1
                    _mark()
                    continue
            i += 1
            continue
        if ch in ' \t\r\n':
            i += 1
            continue
        if ch == '"':
            in_str = True
            i += 1
            continue
        ctx, exp = stack[-1]
        if ch == ':' and exp == 'colon':
            stack[-1] = ('obj', 'value')
            i += 1
            continue
        if ch == ',' and exp == 'comma':
            stack[-1] = (ctx, 'key' if ctx == 'obj' else 'value')
            i += 1
            continue
        if ch == '{' and exp == 'value':
            stack[-1] = (ctx, 'comma')
            stack.append(('obj', 'key'))
            i += 1
            continue
        if ch == '[' and exp == 'value':
            stack[-1] = (ctx, 'comma')
            stack.append(('arr', 'value'))
            i += 1
            continue
        if ch == '}' and ctx == 'obj' and exp in ('key', 'comma'):
            stack.pop()
            i += 1
            if not stack:
                last = text[:i]
                last_stack = []
                break
            stack[-1] = (stack[-1][0], 'comma')
            _mark()
            continue
        if ch == ']' and ctx == 'arr' and exp in ('value', 'comma'):
            stack.pop()
            i += 1
            if not stack:
                break
            stack[-1] = (stack[-1][0], 'comma')
            _mark()
            continue
        if exp == 'value' and text.startswith('true', i):
            i += 4
            stack[-1] = (ctx, 'comma')
            _mark()
            continue
        if exp == 'value' and text.startswith('false', i):
            i += 5
            stack[-1] = (ctx, 'comma')
            _mark()
            continue
        if exp == 'value' and text.startswith('null', i):
            i += 4
            stack[-1] = (ctx, 'comma')
            _mark()
            continue
        if exp == 'value' and (ch == '-' or ch.isdigit()):
            j = i
            if text[j] == '-':
                j += 1
            digits = False
            while j < n and text[j].isdigit():
                digits = True
                j += 1
            if j < n and text[j] == '.':
                j += 1
                while j < n and text[j].isdigit():
                    digits = True
                    j += 1
            if j < n and text[j] in 'eE':
                j += 1
                if j < n and text[j] in '+-':
                    j += 1
                while j < n and text[j].isdigit():
                    j += 1
            if not digits or text[j - 1] not in '0123456789':
                break
            i = j
            stack[-1] = (ctx, 'comma')
            _mark()
            continue
        break
    return _close(last, last_stack)


def first_object(text):
    """The first JSON object and what follows it, even across lines or in a fence."""
    raw = bare_json(text)
    start = raw.find('{')
    if start < 0:
        return None, text or ''
    try:
        parsed, end = json.JSONDecoder().raw_decode(raw[start:])
    except (ValueError, TypeError):
        parsed = _salvage_truncated_object(raw[start:])
        if parsed is None:
            return None, text or ''
        return parsed, ''
    if not isinstance(parsed, dict):
        return None, text or ''
    tail = raw[start + end:].strip()
    if tail.startswith('```'):
        tail = tail[3:].strip()
    return parsed, tail


def reading_object(text):
    """The reader's first JSON object, salvaged when cut off. Empty dict when none."""
    parsed, _tail = first_object(text)
    return parsed if isinstance(parsed, dict) else {}


def _month_key(word):
    """A month name as it is compared: no case, no accents, no final dot."""
    text = unicodedata.normalize('NFKD', str(word or '').casefold().rstrip('.'))
    return ''.join(ch for ch in text if not unicodedata.combining(ch))


@functools.lru_cache(maxsize=8)
def month_words(langs):
    """Month name to number in these languages (``('en_US', 'es_ES')``).

    The names are Babel's, the calendar data Odoo ships: full and short,
    as written in a date and on its own. A word that names two different
    months in these languages is left out.
    """
    try:
        from babel import Locale
    except ImportError:
        return MappingProxyType({})
    seen = {}
    for code in langs or ():
        try:
            loc = Locale.parse(code)
        except Exception:
            continue
        for ctx in ('format', 'stand-alone'):
            for width in ('wide', 'abbreviated'):
                for number, name in loc.months.get(ctx, {}).get(width, {}).items():
                    key = _month_key(name)
                    if key:
                        seen.setdefault(key, set()).add(number)
    return MappingProxyType({
        key: numbers.pop() for key, numbers in seen.items() if len(numbers) == 1
    })


def printed_day(value, months=None):
    """A calendar day from a printed date, or false when it is not one.

    The paper prints ``15/07/2026``, ``15-07-2026``, ``2026-07-15``,
    ``17/08/26`` and the same day with a clock after it. A two-digit year
    follows Python: 00 to 68 are the 2000s, 69 to 99 are the 1900s.
    Spaces around the separators are the same date. A pre-printed pad
    puts a short word between the three numbers (``30 de 10 de 26``):
    a word of up to three letters between spaces separates them too. A
    digit the reader could not make out (``3?``) is not a date.
    With ``months`` (:func:`month_words`), a month written as a word is
    that month's number: the day still comes first, then the month.
    """
    text = str(value or '').strip()
    if not text:
        return False
    compact = re.sub(r'\s+', '', text)
    candidates = [text, compact, text.split('T')[0].split(' ')[0]]
    for match in re.finditer(
        r'(?<!\d)(\d{4}-\d{1,2}-\d{1,2}'
        r'|\d{1,2}[/.-]\d{1,2}[/.-]\d{4}'
        r'|\d{1,2}[/.-]\d{1,2}[/.-]\d{2})(?!\d)',
        compact,
    ):
        candidates.append(match.group(1))
    formats = (
        '%Y-%m-%d', '%Y/%m/%d', '%Y.%m.%d',
        '%d/%m/%Y', '%d-%m-%Y', '%d.%m.%Y',
        '%d/%m/%y', '%d-%m-%y', '%d.%m.%y',
    )
    seen = set()
    for token in candidates:
        if not token or token in seen:
            continue
        seen.add(token)
        for fmt in formats:
            try:
                return datetime.strptime(token, fmt).date()
            except ValueError:
                continue
    sep = r'(?:\s*[/.-]\s*|\s+(?:[^\W\d_]{1,3}\s+)?)'
    for match in re.finditer(
        r'(?<!\d)(\d{1,2})' + sep + r'(\d{1,2})' + sep + r'(\d{4}|\d{2})(?!\d)',
        text,
    ):
        dd, mm, yy = match.groups()
        fmt = '%d %m %Y' if len(yy) == 4 else '%d %m %y'
        try:
            return datetime.strptime('%s %s %s' % (dd, mm, yy), fmt).date()
        except ValueError:
            continue
    if months:
        def _number(match):
            found = months.get(_month_key(match.group(0)))
            return str(found) if found else match.group(0)
        named = re.sub(r'[^\W\d_]+\.?', _number, text)
        if named != text:
            return printed_day(named)
    return False


# Kept once the capture is done. Big enough to look at, not to read a digit.
ARCHIVE_SIDE = 1600
ARCHIVE_QUALITY = 80


def shrink_photo_bytes(data):
    """A smaller JPEG of this photo. The original comes back if it is already small.

    The camera file is what the reader needs. Once its kind has used the
    read, the stored copy only has to be looked at.
    """
    if not data:
        return data
    from odoo.addons.pns_base.utils.pdf_io import as_picture, picture_size

    size = picture_size(data)
    if not size:
        return data
    if max(size) <= ARCHIVE_SIDE and len(data) <= 400 * 1024:
        return data
    shrunk = as_picture(data, ARCHIVE_SIDE, ARCHIVE_QUALITY)
    return shrunk if shrunk and len(shrunk) < len(data) else data
