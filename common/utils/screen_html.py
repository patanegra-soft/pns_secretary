# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2025-2026 Patanegra Soft <https://patanegra.com>
"""Engine reply → HTML the walkie can paint.

Keeps tables the motor already sent (and markdown pipe tables). Drops
script and event handlers. Does not invent captions, headers or cells.
"""

import re

from html import escape, unescape
from html.parser import HTMLParser

from .speakable import _MD_PIPE_ROW_RE, _MD_PIPE_SEP_RE

# How the engine says "this cell is a record": the Odoo form link.
_RECORD_HREF_RE = re.compile(
    r'^/web#id=(\d+)&(?:amp;)?model=([A-Za-z_][\w.]*)',
)

# Prose arrives in markdown: a link, a bold word, a code span. Left alone
# it reads as punctuation soup on the phone.
# How the walkie asks for a day: the phone has a picker, the microphone
# only has the numbers the transcriber thought it heard.
_ASK_DATE_RE = re.compile(r'\[\[date:([^\]\n]{1,60})\]\]')

_MD_LINK_RE = re.compile(r'\[([^\]\n]+)\]\(([^)\s]+)\)')
_MD_BOLD_RE = re.compile(r'\*\*([^*\n]+)\*\*')
_MD_CODE_RE = re.compile(r'`([^`\n]+)`')
_MD_BULLET_RE = re.compile(r'^([ \t]*)[-*]\s+(.+)$')

_ALLOWED = frozenset((
    'a', 'b', 'br', 'caption', 'code', 'col', 'colgroup', 'div', 'em',
    'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'i', 'li', 'ol', 'p', 'pre',
    'span', 'strong', 'table', 'tbody', 'td', 'tfoot', 'th', 'thead',
    'tr', 'u', 'ul', 'img',
))
_VOID = frozenset(('br', 'col', 'img'))
_SKIP = frozenset((
    'script', 'style', 'iframe', 'object', 'embed', 'link', 'meta',
))
# Inside these, asterisks and backticks are the text, not markup.
_VERBATIM = frozenset(('code', 'pre'))
_ATTR = frozenset((
    'class', 'colspan', 'rowspan', 'scope', 'href', 'rel', 'target',
    'alt', 'src',
))
# A picture the engine already pointed at. The model and the field are
# whatever that address says. The bytes are not in the reply.
_WEB_IMAGE_RE = re.compile(
    r'^/web/image/([A-Za-z_][\w.]*)/(\d+)/([A-Za-z_][\w]*)$',
)
_DATA_IMAGE_RE = re.compile(
    r'^data:image/(png|jpe?g|gif|webp);base64,[A-Za-z0-9+/=\s]+$',
    re.I,
)
_REMOTE_IMAGE_RE = re.compile(r'^https?://[^\s"\'<>]+$', re.I)
_MD_IMG_RE = re.compile(r'!\[([^\]\n]*)\]\(([^)\s]+)\)')
_BARE_WEB_RE = re.compile(
    r'/web/image/[A-Za-z_][\w.]*/\d+/[A-Za-z_][\w]*',
)
_BARE_DATA_RE = re.compile(
    r'data:image/(?:png|jpe?g|gif|webp);base64,[A-Za-z0-9+/=]+',
    re.I,
)
# The marks the first pass leaves for the page: a record said in prose, a
# row of a table, a day to pick. Read back from a stored thread, they are
# kept only in that shape.
_ROW_ID_RE = re.compile(r'^\d+$')
_MARKS = {
    'tr': {'data-id': _ROW_ID_RE},
    'span': {
        'data-model': re.compile(r'^[A-Za-z_][\w.]*$'),
        'data-id': _ROW_ID_RE,
        'data-ask': re.compile(r'^date$'),
    },
}


def screen_html(text):
    """Safe HTML for the assistant bubble. Empty in, empty out."""
    if not isinstance(text, str) or not text.strip():
        return ''
    return _sanitize(_md_lists_to_html(_md_tables_to_html(text)))


def stored_html(html):
    """A reply or a table kept on the thread, cleaned again on its way back.

    It was clean when it was written, but the row is read as whatever it
    holds now. Same rules as a fresh reply, without reading markdown twice,
    and keeping the marks the first pass left for the page.
    """
    if not isinstance(html, str) or not html.strip():
        return ''
    return _sanitize(html, stored=True)


def _split_md_row(line):
    line = line.strip()
    if line.startswith('|'):
        line = line[1:]
    if line.endswith('|'):
        line = line[:-1]
    return [cell.strip() for cell in line.split('|')]


def _md_table_html(headers, rows):
    parts = ['<div class="table-wrap"><table><thead><tr>']
    for cell in headers:
        parts.append('<th>%s</th>' % escape(cell))
    parts.append('</tr></thead><tbody>')
    for row in rows:
        parts.append('<tr>')
        for cell in row:
            parts.append('<td>%s</td>' % escape(cell))
        parts.append('</tr>')
    parts.append('</tbody></table></div>')
    return ''.join(parts)


def _md_tables_to_html(text):
    lines = text.splitlines()
    out = []
    i = 0
    while i < len(lines):
        nxt = lines[i + 1] if i + 1 < len(lines) else ''
        if _MD_PIPE_ROW_RE.match(lines[i]) and _MD_PIPE_SEP_RE.match(nxt):
            headers = _split_md_row(lines[i])
            i += 2
            rows = []
            while i < len(lines) and _MD_PIPE_ROW_RE.match(lines[i]):
                rows.append(_split_md_row(lines[i]))
                i += 1
            out.append(_md_table_html(headers, rows))
            continue
        out.append(lines[i])
        i += 1
    return '\n'.join(out)


def _md_list_html(items):
    """Bullets as a list, with the indented ones hanging off the line above."""
    parts = []
    depth = 0
    for indent, text in items:
        want = 2 if indent >= 2 else 1
        while depth < want:
            parts.append('<ul>')
            depth += 1
        while depth > want:
            parts.append('</ul>')
            depth -= 1
        parts.append('<li>%s</li>' % text)
    parts.append('</ul>' * depth)
    return ''.join(parts)


def _md_lists_to_html(text):
    """``- item`` lines become a list; the rest of the prose is untouched."""
    lines = text.splitlines()
    out = []
    i = 0
    while i < len(lines):
        if not _MD_BULLET_RE.match(lines[i]):
            out.append(lines[i])
            i += 1
            continue
        block = []
        while i < len(lines):
            found = _MD_BULLET_RE.match(lines[i])
            if not found:
                break
            block.append((len(found.group(1)), found.group(2)))
            i += 1
        out.append(_md_list_html(block))
    # The bubble keeps line breaks, so a newline left beside the list would
    # read as an empty line the writer never typed.
    return '\n'.join(out).replace('\n<ul>', '<ul>').replace('</ul>\n', '</ul>')


def _safe_href(value):
    href = (value or '').strip()
    low = href.lower()
    if low.startswith('https://') or low.startswith('http://') or href.startswith('#'):
        return href
    if _RECORD_HREF_RE.match(href):
        return href
    return ''


def _record_cell(attrs):
    """Model and id of a record link, or nothing.

    The engine writes the record into one cell of the table as a link to the
    Odoo form. That cell keeps the form link (same as Chatboo / the FAB
    listing). A name said in prose becomes a mark the page can pick up.
    """
    for name, value in attrs:
        if (name or '').lower() != 'href':
            continue
        found = _RECORD_HREF_RE.match((value or '').strip())
        if found:
            return found.group(2), found.group(1)
    return None


def _open_odoo_a(model, rid):
    """Form link the walkie already paints on FAB listings."""
    href = '/web#id=%s&amp;model=%s&amp;view_type=form' % (
        escape(str(rid), quote=True),
        escape(str(model), quote=True),
    )
    return (
        '<a class="open-odoo" href="%s" target="_blank" rel="noopener">' % href
    )


def _md_link(match, in_table=False):
    """A markdown link: a record to open, a mark, a web address, or its words.

    The text was escaped without quotes, so the href is read back to plain
    text and escaped again for the attribute: a quote in the address must
    not end it.
    """
    label, href = match.group(1), match.group(2)
    found = _RECORD_HREF_RE.match(href)
    if found:
        model, rid = found.group(2), found.group(1)
        if in_table:
            return '%s%s</a>' % (_open_odoo_a(model, rid), label)
        return '<span class="rec" data-model="%s" data-id="%s">%s</span>' % (
            model, rid, label,
        )
    safe = _safe_href(href)
    if not safe:
        return label
    return '<a href="%s">%s</a>' % (escape(unescape(safe), quote=True), label)


def _ask_date(match):
    """The marker the walkie wrote, as the hook the page hangs a picker on."""
    label = match.group(1).strip()
    return '<span class="ask-date" data-ask="date">%s</span>' % label


def _img_from_attrs(attrs, stored=False):
    src = ''
    alt = ''
    for name, value in attrs:
        key = (name or '').lower()
        if key == 'src':
            src = value or ''
        elif key == 'alt':
            alt = value or ''
        elif stored and key in ('data-odoo-image', 'data-remote-image') and not src:
            src = value or ''
    return _img_html(src, alt)


def _marks_html(tag, attrs):
    """The page's own marks on a stored tag, when they have their shape."""
    allowed = _MARKS.get(tag) or {}
    bits = []
    for name, value in attrs:
        key = (name or '').lower()
        shape = allowed.get(key)
        if shape is not None and value and shape.match(value):
            bits.append(' %s="%s"' % (key, escape(value, quote=True)))
    return ''.join(bits)


def _img_html(src, alt=''):
    """One picture, or nothing. The address has to be a picture address.

    This Odoo, bytes already in the reply, or another site through the
    walkie door. The phone never calls that site: Odoo fetches the picture
    only from a host the URL policy allows, and the address can carry
    whatever the reply read.
    """
    src = (src or '').strip()
    label = escape(re.sub(r'\s+', ' ', (alt or '').strip())[:80], quote=True)
    web = _WEB_IMAGE_RE.match(src)
    if web:
        path = '/web/image/%s/%s/%s' % web.groups()
        return '<img data-odoo-image="%s" alt="%s">' % (
            escape(path, quote=True), label,
        )
    if _DATA_IMAGE_RE.match(src):
        packed = re.sub(r'\s+', '', src)
        return '<img src="%s" alt="%s">' % (escape(packed, quote=True), label)
    if _REMOTE_IMAGE_RE.match(src):
        return '<img data-remote-image="%s" alt="%s">' % (
            escape(src, quote=True), label,
        )
    return ''


def _bare_images(escaped):
    """A picture address left as words, turned into the same tag."""
    def _web(match):
        return _img_html(match.group(0)) or match.group(0)

    def _data(match):
        return _img_html(match.group(0)) or match.group(0)

    return _BARE_DATA_RE.sub(_data, _BARE_WEB_RE.sub(_web, escaped))


def _inline_md(text, in_table=False):
    """The markdown the engine wrote in prose, as tags. Nothing is added."""
    pieces = []
    pos = 0
    for match in _MD_IMG_RE.finditer(text):
        pieces.append(_bare_images(escape(text[pos:match.start()], quote=False)))
        tag = _img_html(match.group(2), match.group(1))
        pieces.append(tag or escape(match.group(0), quote=False))
        pos = match.end()
    pieces.append(_bare_images(escape(text[pos:], quote=False)))
    out = ''.join(pieces)
    out = _ASK_DATE_RE.sub(_ask_date, out)
    out = _MD_LINK_RE.sub(
        lambda match: _md_link(match, in_table=in_table), out,
    )
    out = _MD_CODE_RE.sub(r'<code>\1</code>', out)
    return _MD_BOLD_RE.sub(r'<strong>\1</strong>', out)


def _attr_html(tag, attrs):
    bits = []
    for name, value in attrs:
        key = (name or '').lower()
        if key not in _ATTR or value is None:
            continue
        if key.startswith('on'):
            continue
        if key == 'href':
            if tag != 'a':
                continue
            value = _safe_href(value)
            if not value:
                continue
        if key == 'target' and value != '_blank':
            continue
        if key == 'rel' and 'noopener' not in (value or '').lower():
            continue
        bits.append(' %s="%s"' % (key, escape(value, quote=True)))
    return ''.join(bits)


class _Sanitizer(HTMLParser):

    def __init__(self, stored=False):
        HTMLParser.__init__(self, convert_charrefs=True)
        self.stored = stored
        self.parts = []
        self._skip = 0
        self._verbatim = 0
        self._td = 0
        self._anchors = []

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag in _SKIP:
            self._skip += 1
            return
        if self._skip or tag not in _ALLOWED:
            return
        if tag == 'img':
            painted = _img_from_attrs(attrs, self.stored)
            if painted:
                self.parts.append(painted)
            return
        if tag in ('td', 'th'):
            self._td += 1
        if tag in _VERBATIM:
            self._verbatim += 1
        if tag == 'a':
            record = _record_cell(attrs)
            if record and self._td:
                self._anchors.append('odoo')
                self.parts.append(_open_odoo_a(record[0], record[1]))
                return
            self._anchors.append('rec' if record else 'plain')
            if record:
                self.parts.append(
                    '<span class="rec" data-model="%s" data-id="%s">' % (
                        escape(record[0], quote=True),
                        escape(record[1], quote=True),
                    )
                )
                return
        extra = _attr_html(tag, attrs)
        if self.stored:
            extra += _marks_html(tag, attrs)
        if tag in _VOID:
            self.parts.append('<%s%s />' % (tag, extra))
            return
        self.parts.append('<%s%s>' % (tag, extra))

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in _SKIP:
            self._skip = max(0, self._skip - 1)
            return
        if self._skip or tag not in _ALLOWED or tag in _VOID:
            return
        if tag in ('td', 'th'):
            self._td = max(0, self._td - 1)
        if tag in _VERBATIM:
            self._verbatim = max(0, self._verbatim - 1)
        if tag == 'a' and self._anchors:
            kind = self._anchors.pop()
            if kind == 'rec':
                self.parts.append('</span>')
                return
        self.parts.append('</%s>' % tag)

    def handle_data(self, data):
        if self._skip or not data:
            return
        if self._verbatim or self.stored:
            self.parts.append(escape(data, quote=False))
            return
        self.parts.append(_inline_md(data, in_table=bool(self._td)))

    def handle_startendtag(self, tag, attrs):
        tag = tag.lower()
        if self._skip or tag in _SKIP or tag not in _ALLOWED:
            return
        if tag == 'img':
            painted = _img_from_attrs(attrs, self.stored)
            if painted:
                self.parts.append(painted)
            return
        extra = _attr_html(tag, attrs)
        if tag in _VOID:
            self.parts.append('<%s%s />' % (tag, extra))
            return
        self.parts.append('<%s%s></%s>' % (tag, extra, tag))


def _sanitize(html, stored=False):
    parser = _Sanitizer(stored=stored)
    try:
        parser.feed(html)
        parser.close()
    except Exception:
        return escape(html, quote=False)
    return ''.join(parser.parts)
