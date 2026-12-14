# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""A new shot keeps one capture pin, the same way it keeps one photo."""
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_BATCH = (
    _ROOT / 'common' / 'models' / 'secretary_scan_batch.py'
).read_text(encoding='utf-8')
_JS = (
    _ROOT / 'common' / 'static' / 'src' / 'app' / 'js' / 'app.js'
).read_text(encoding='utf-8')


def test_turning_a_photo_stores_it_without_reading_again():
    turn = _BATCH.split('def turn_shot')[1].split('def replace_shot')[0]
    assert "write({'image': image})" in turn
    assert '_queue_line' not in turn
    page = (
        _ROOT / 'common' / 'controllers' / 'secretary.py'
    ).read_text(encoding='utf-8')
    assert "'/secretary/batch/turn'" in page
    js = _JS.split('function bakeTurn')[1].split('function disarmLineNote')[0]
    assert "'/secretary/batch/turn'" in js
    assert 'rotate((clockwise ? 1 : -1) * Math.PI / 2)' in _JS


def test_a_new_photo_drops_the_old_pin():
    shot = _BATCH.split('def replace_shot')[1].split('\n    def ')[0]
    assert 'drop_place()' in shot
    pin = _BATCH.split('def pin_place')[1].split('\n    def ')[0]
    assert 'drop_place()' in pin
    row = _BATCH.split('def phone_row')[1].split('\n    def ')[0]
    assert '_copy_place' not in row


def test_the_pile_hands_its_last_pin_to_the_kind():
    last = _BATCH.split('def last_place_line')[1].split('def phone_payload')[0]
    assert "sorted('sequence')" in last
    phone = _JS.split('function placeNow')[1].split('function openHere')[0]
    assert 'lastPlace' in phone
    assert 'keepPlace(pos)' in phone
    assert "'/secretary/batch/place'" in _JS
    row = _BATCH.split('def phone_row')[1].split('return {')[0]
    assert 'zlib.adler32(self.image' in row
    assert 'write_date' not in row
    later = _BATCH.split('def pin_later')[1].split('def last_place_line')[0]
    assert '_place_attachment()' in later
    assert 'drop_place()' not in later
    assert '_capture_pinned(line)' in later


def test_the_phone_title_follows_the_last_pin():
    apply = _JS.split('function applyBatch')[1].split('function ')[0]
    chunk = apply.split('const spot = pileSpot(lines);')[1]
    assert "li.dataset.place = spot.place || ''" in chunk
    assert "li.dataset.where = spot.where || ''" in chunk
    assert 'if (spot.place) li.dataset.place' not in chunk
    spot = _JS.split('function pileSpot')[1].split('function placePair')[0]
    assert 'rows.length - 1' in spot