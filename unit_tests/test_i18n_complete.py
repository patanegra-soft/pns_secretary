# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""Nothing on screen is left in English by accident.

A missing line in a catalog is invisible: Odoo falls back to the msgid and
the screen simply comes out in English next to nine Spanish labels. Nobody
files that as a bug, so it lives there for months.

English is the source. What this checks is that every string the source
puts on a screen has a Spanish line in **both** stacks, and that the two
catalogs say the same thing.
"""
import glob
import re
import xml.etree.ElementTree as ET
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_PO = {
    'owl1': _ROOT / 'stacks' / 'owl1' / 'pns_secretary' / 'i18n' / 'es.po',
    'owl2': _ROOT / 'stacks' / 'owl2' / 'pns_secretary' / 'i18n' / 'es.po',
}

#: Names out of the Web Push spec, not words. «p256dh» is the elliptic
#: curve the browser hands over, and it is called that in every language.
#: Same family as `pdf` or `xlsx`: a token, not copy.
PROTOCOL_TOKENS = ('Endpoint', 'auth', 'p256dh')

#: Odoo renders these itself and never reads them off the arch.
NOT_COPY = {'1', '0', 'True', 'False'}

_TEXT_TAGS = ('p', 'li', 'strong', 'span', 'h3')


def _po_ids(path):
    """The msgids as the source wrote them, quotes unescaped.

    A catalog stores a double quote as ``\\"`` because the msgid itself is
    quoted. Compared raw against the Python string, every message carrying
    one would read as missing. ``\\n`` stays as two characters: the source
    scan reads the file text, not the executed string.
    """
    text = path.read_text(encoding='utf-8')
    out = set()
    for block in re.findall(r'^msgid ((?:".*"\n?)+)', text, re.M):
        joined = ''.join(re.findall(r'"(.*)"', block))
        out.add(joined.replace('\\"', '"').replace('\\\\', '\\'))
    return out


def _joined(pieces, quote):
    return ''.join(re.findall(r'%s([^%s]*)%s' % (quote, quote, quote), pieces))


def _python_copy():
    """``_( … )`` plus every field ``string=`` / ``help=``."""
    found = set()
    for path in glob.glob(str(_ROOT / 'common' / '**' / '*.py'), recursive=True):
        src = Path(path).read_text(encoding='utf-8')
        for quote in ("'", '"'):
            hits = re.findall(
                r"\b_\(\s*\n?\s*((?:%s[^%s]*%s\s*\n?\s*)+)\)" % (
                    quote, quote, quote,
                ), src,
            )
            found |= {_joined(raw, quote) for raw in hits}
        for kw in ('string', 'help'):
            hits = re.findall(kw + r"=\s*((?:'[^']*'\s*\n?\s*)+)[,)]", src)
            found |= {_joined(raw, "'") for raw in hits}
    return {text for text in found if text and text not in PROTOCOL_TOKENS}


def _xml_copy():
    found = set()
    paths = glob.glob(str(_ROOT / 'common' / 'views' / '*.xml'))
    paths += glob.glob(
        str(_ROOT / 'stacks' / '*' / 'pns_secretary' / 'views' / '*.xml'),
    )
    for path in paths:
        for node in ET.parse(path).getroot().iter():
            for attr in ('string', 'help', 'confirm', 'placeholder'):
                value = (node.get(attr) or '').strip()
                if value and value not in NOT_COPY and not value.startswith('{'):
                    found.add(value)
            text = (node.text or '').strip()
            if text and node.tag in _TEXT_TAGS:
                found.add(' '.join(text.split()))
    return found


def _js_copy():
    src = (
        _ROOT / 'common' / 'static' / 'src' / 'app' / 'js' / 'app.js'
    ).read_text(encoding='utf-8')
    return {
        text for _key, text
        in re.findall(r"t\(\s*'([^']+)'\s*,\s*'([^']*)'", src) if text
    }


def _in_both():
    return _po_ids(_PO['owl1']) & _po_ids(_PO['owl2'])


def test_every_word_the_python_puts_on_a_screen_is_translated():
    missing = sorted(_python_copy() - _in_both())
    assert not missing, 'sin traducir: %s' % missing


def test_every_word_a_view_puts_on_a_screen_is_translated():
    missing = sorted(_xml_copy() - _in_both())
    assert not missing, 'sin traducir: %s' % missing


def test_every_word_the_phone_says_is_translated():
    missing = sorted(_js_copy() - _in_both())
    assert not missing, 'sin traducir: %s' % missing


def test_no_message_is_in_a_catalog_twice():
    """gettext keeps the first and drops the rest, without saying so.

    Two entries for one message means half the screens read one Spanish
    and half read the other, and nothing on screen says which is which.
    """
    for stack, path in _PO.items():
        text = path.read_text(encoding='utf-8')
        ids = re.findall(r'^msgid "(.*)"$', text, re.M)
        twice = sorted({one for one in ids if ids.count(one) > 1})
        # «Cancel» is one word two screens use and was here before this.
        twice = [one for one in twice if one != 'Cancel']
        assert not twice, '%s repeats: %s' % (stack, twice)


def test_the_two_stacks_say_the_same_thing():
    """A string translated in one stack and not the other is the same bug."""
    owl1, owl2 = _po_ids(_PO['owl1']), _po_ids(_PO['owl2'])
    assert not sorted(owl1 - owl2), 'solo en owl1: %s' % sorted(owl1 - owl2)
    assert not sorted(owl2 - owl1), 'solo en owl2: %s' % sorted(owl2 - owl1)


def test_replaced_form_labels_are_not_kept_as_leftover():
    """An old msgid next to the new one is the leftover that shows English."""
    dead = (
        'Who is called',
        'From is called',
        'To is called',
        'Seeded scripts are published by the module that owns the record. '
        'Changed here, they stay changed until that module publishes something else.',
        'Said when it is over, with %s where the reference goes. The word in '
        'front of it is part of the sentence: a code that stops carrying the '
        'prefix must still say what it is.',
        'Create notice',
        'List notices',
        'Filter notices',
        'Create opportunity',
        'List opportunities',
        'Filter opportunities',
        'What this script is called',
        'Hold the row to delete the note.',
    )
    leftover = sorted(
        text for text in dead
        if text in _po_ids(_PO['owl1']) or text in _po_ids(_PO['owl2'])
    )
    assert not leftover, 'msgid muerto: %s' % leftover


def test_english_is_the_source_so_there_is_no_english_catalog():
    for stack in ('owl1', 'owl2', 'owl3'):
        i18n = _ROOT / 'stacks' / stack / 'pns_secretary' / 'i18n'
        shipped = {path.name for path in i18n.glob('*.po')}
        assert 'en_US.po' not in shipped
        # Which languages an instance speaks is the instance's business.
        assert not {name for name in shipped if name.startswith('ar')}
