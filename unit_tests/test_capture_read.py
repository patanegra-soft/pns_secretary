# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""What a photo reader said, read the same way for every kind of capture."""
import sys
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT / 'common'))

from utils import capture_read  # noqa: E402


def test_a_two_digit_year_is_the_day_on_the_paper():
    assert str(capture_read.printed_day('17/08/26')) == '2026-08-17'
    assert str(capture_read.printed_day('15/07/2026')) == '2026-07-15'
    assert str(capture_read.printed_day('el 17/08/26')) == '2026-08-17'
    assert capture_read.printed_day('') is False
    assert str(capture_read.printed_day('30 de 10 de 26')) == '2026-10-30'
    assert capture_read.printed_day('30 de 13 de 26') is False
    assert capture_read.printed_day('3? de 1? de 26') is False


def test_a_month_written_as_a_word_is_that_month():
    pytest.importorskip('babel')
    months = capture_read.month_words(('es_ES', 'fr_FR', 'it_IT'))
    day = capture_read.printed_day
    assert str(day('4 de noviembre de 2026', months)) == '2026-11-04'
    assert str(day('4 NOV. 2026', months)) == '2026-11-04'
    assert str(day('4-nov-26', months)) == '2026-11-04'
    assert str(day('12 agosto 2026', months)) == '2026-08-12'
    assert str(day('12 aout 2026', months)) == '2026-08-12'
    assert str(day('5 novembre 2026', months)) == '2026-11-05'
    assert day('4 de noviembre de 2026') is False
    assert day('4 de ACME de 2026', months) is False


def test_a_word_for_two_months_is_no_month():
    pytest.importorskip('babel')
    one = capture_read.month_words(('cs_CZ',))
    both = capture_read.month_words(('cs_CZ', 'hr_HR'))
    assert one.get('listopad') == 11
    assert 'listopad' not in both
    assert capture_read.month_words(('xx_NOPE',)) == {}


def test_the_object_is_read_across_lines_in_a_fence_or_cut_off():
    assert capture_read.reading_object('```json\n{\n  "a": 1\n}\n```') == {'a': 1}
    assert capture_read.reading_object('{"a": 1, "b": "x", "c":') == {'a': 1, 'b': 'x'}
    assert capture_read.reading_object('no object here') == {}
    assert capture_read.object_cut_off('{"a": 1, "b":')
    assert not capture_read.object_cut_off('{"a": 1}')
    assert not capture_read.object_cut_off('no object here')


def test_the_context_body_is_its_domain_knowledge():
    content = '<x><domain_knowledge>\n Read it.\n</domain_knowledge></x>'
    assert capture_read.context_body(content) == 'Read it.'
    assert capture_read.context_body('<x/>') == ''


@pytest.mark.usefixtures('pns_base_pdf_io')
def test_archive_jpeg_is_smaller_than_the_camera_file():
    from PIL import Image
    import io

    big = Image.new('RGB', (3000, 4000), 'white')
    raw = io.BytesIO()
    big.save(raw, format='JPEG', quality=95)
    blob = raw.getvalue()
    small = capture_read.shrink_photo_bytes(blob)
    assert len(small) < len(blob)
    again = Image.open(io.BytesIO(small))
    assert max(again.size) <= capture_read.ARCHIVE_SIDE


@pytest.mark.usefixtures('pns_base_pdf_io')
def test_a_small_photo_is_kept_and_what_is_not_a_photo_comes_back_as_it_came():
    from PIL import Image
    import io

    raw = io.BytesIO()
    Image.new('RGB', (800, 600), 'white').save(raw, format='JPEG')
    blob = raw.getvalue()
    assert capture_read.shrink_photo_bytes(blob) == blob
    assert capture_read.shrink_photo_bytes(b'%PDF-1.4 not a photo') == b'%PDF-1.4 not a photo'


def test_the_archive_copy_is_made_by_pns_base():
    body = (
        _ROOT / 'common' / 'utils' / 'capture_read.py'
    ).read_text(encoding='utf-8').split('def shrink_photo_bytes')[1]
    assert 'from odoo.addons.pns_base.utils.pdf_io import as_picture, picture_size' in body
    assert 'from PIL' not in body


def test_nothing_of_a_ticket_lives_in_the_shared_reader():
    body = (_ROOT / 'common' / 'utils' / 'capture_read.py').read_text(encoding='utf-8')
    for word in ('ticket', 'pago', 'TICKET_KINDS'):
        assert word not in body
