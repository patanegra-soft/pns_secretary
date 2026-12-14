# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""The progress bar and the drop box every reading window here uses (Billables, CMMS)."""
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_JS_DIR = ('static', 'src', 'js')


def _stack(stack, *parts):
    return _ROOT.joinpath('stacks', stack, 'pns_secretary', *parts).read_text(encoding='utf-8')


def test_a_window_that_brings_its_own_words_keeps_them():
    owl1 = _stack('owl1', *_JS_DIR, 'pdf_progress_v14.js')
    owl2 = _stack('owl2', *_JS_DIR, 'pdf_progress.js')
    for js in (owl1, owl2):
        assert 'data.progress_reading' in js
        assert 'data.progress_closing' in js


def test_the_progress_asks_by_itself_and_says_when_it_ends():
    owl1 = _stack('owl1', *_JS_DIR, 'pdf_progress_v14.js')
    owl2 = _stack('owl2', *_JS_DIR, 'pdf_progress.js')
    tpl = _stack('owl2', 'static', 'src', 'xml', 'pdf_progress.xml')
    for js in (owl1, owl2):
        assert "'secretary_pdf_progress'" in js or '"secretary_pdf_progress"' in js
        assert 'progress-bar-animated' in js + tpl
        assert 'Finished: %s of %s files became billables.' in js
        assert 'clearTimeout' in js
    assert "trigger_up('reload')" in owl1
    done = owl1.split("row.state === 'done'")[1].split('row.pending')[0]
    assert "trigger_up('reload')" in done
    assert 'data.result' in owl1
    assert 'this.data.result' in owl2
    assert 'record.load()' in owl2
    assets = _stack('owl1', 'views', 'assets.xml')
    manifest = _stack('owl2', '__manifest__.py')
    assert 'pdf_progress_v14.js' in assets
    assert 'pdf_progress.js' in manifest and 'pdf_progress.xml' in manifest


def test_files_can_be_dropped_on_the_same_attach_input():
    owl1 = _stack('owl1', *_JS_DIR, 'file_drop_v14.js')
    owl2 = _stack('owl2', *_JS_DIR, 'file_drop.js')
    tpl = _stack('owl2', 'static', 'src', 'xml', 'file_drop.xml')
    css = (_ROOT / 'common' / 'static' / 'src' / 'css' / 'file_drop.css').read_text(encoding='utf-8')
    for js in (owl1, owl2):
        assert 'input.o_input_file' in js
        assert 'input.files = files' in js
        assert 'image/svg+xml' in js
        assert '/web/content' in js
        assert 'same-origin' in js
        assert "set('download'" in js or 'set("download"' in js
        assert 'new File(' in js
        assert 'Drop PDFs or pictures here' in js
    assert 'this._onFileChanged(' in owl1
    assert 't-inherit="web.Many2ManyBinaryField"' in tpl
    assert 'o_secretary_drop_over' in css
    assets = _stack('owl1', 'views', 'assets.xml')
    manifest = _stack('owl2', '__manifest__.py')
    assert 'file_drop_v14.js' in assets and 'file_drop.css' in assets
    assert 'file_drop.js' in manifest and 'file_drop.xml' in manifest and 'file_drop.css' in manifest


def test_spanish():
    for stack in ('owl1', 'owl2', 'owl3'):
        text = _stack(stack, 'i18n', 'es.po')
        assert 'msgid "Reading file %s of %s…"\nmsgstr "Leyendo fichero %s de %s…"' in text
        assert 'msgid "Drop PDFs or pictures here"\nmsgstr "Suelta aquí PDFs o imágenes"' in text
        assert 'msgid "or drop its link on this server"\nmsgstr "o suelta su enlace en este servidor"' in text
        assert 'msgid "That is the icon, not the file."\nmsgstr "Eso es el icono, no el archivo."' in text
        assert 'msgid "or use the button below"' not in text
