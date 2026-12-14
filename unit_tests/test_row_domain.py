# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""Which rows belong on a field's list, written either way.

Odoo's own expression builder hands out Python —tuples and a capital
``False``— and a backup file carries JSON, where the same domain is all
square brackets and a lowercase ``false``. Reading only one of the two
dropped the other without a word: the card then offered the whole table,
which reads as a filter working badly rather than one that never ran.
"""
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT / 'common'))

_TPL = (
    _ROOT / 'common' / 'models' / 'secretary_script_template.py'
).read_text(encoding='utf-8')


def _read_domain():
    """``read_domain`` on its own, without Odoo behind it."""
    import ast
    import json

    source = _TPL.split('def read_domain(raw):')[1].split('\nAKA_SEP')[0]
    source = source.split('\n\nclass ')[0]
    scope = {'json': json, 'ast': ast}
    exec('def read_domain(raw):' + source, scope)  # noqa: S102
    return scope['read_domain']


def test_the_expression_builder_and_a_backup_file_say_the_same_thing():
    read = _read_domain()
    wanted = [['parent_id', '=', False]]
    # What Odoo's own builder writes.
    assert read('[("parent_id", "=", False)]') == wanted
    assert read("[('parent_id', '=', False)]") == wanted
    # What a backup file carries.
    assert read('[["parent_id", "=", false]]') == wanted


def test_nothing_in_means_no_filter_and_not_a_broken_card():
    read = _read_domain()
    assert read('') == []
    assert read(None) == []
    assert read('   ') == []


def test_a_domain_nobody_can_read_is_refused_at_the_form():
    """It used to filter nothing and say nothing, which looks the same."""
    read = _read_domain()
    assert read('[("parent_id", "=", ') == []
    assert read('parent_id = False') == []
    # And the form does not let it in, so the silence never happens.
    check = _TPL.split('def _check_the_domain_can_be_read')[1].split(
        '\n    def ',
    )[0]
    assert 'ValidationError' in check
    assert 'if text and not read_domain(text):' in check
    assert "@api.constrains('domain')" in _TPL


def test_the_reader_is_the_one_the_script_uses():
    """Two readers would drift, and only one of them is the one on screen."""
    rows = _TPL.split('def rows_domain')[1].split('\n    def ')[0]
    assert 'return read_domain(self.domain)' in rows
    assert 'json.loads' not in rows


def test_the_seed_writes_the_dialect_the_builder_hands_out():
    """Two dialects on screen left the reader guessing which one was wanted."""
    write = _TPL.split('def write_domain(domain):')[1].split('\n\nclass ')[0]
    assert 'repr(' in write
    assert 'tuple(bit)' in write
    kind = (
        _ROOT / 'common' / 'models' / 'secretary_draft_kind.py'
    ).read_text(encoding='utf-8')
    assert "'domain': write_domain(spec.get('domain'))" in kind
    assert 'json.dumps(spec' not in kind
    # And what it writes is what the reader reads back.
    read = _read_domain()
    assert read(repr([('parent_id', '=', False)])) == [['parent_id', '=', False]]
