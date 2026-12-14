# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
from pathlib import Path
import sys

_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT / 'common'))

from utils.screen_html import screen_html  # noqa: E402
from utils.speakable import speakable_text  # noqa: E402


def test_screen_html_keeps_table_drops_script():
    raw = (
        'Two people this week.\n'
        '<table><caption>Visits</caption>'
        '<tr><th>name</th></tr>'
        '<tr><td>Juan Pérez</td></tr></table>'
        '<script>alert(1)</script>'
        'María López called afterwards.'
    )
    out = screen_html(raw)
    assert '<table>' in out
    assert 'Juan Pérez' in out
    assert 'Visits' in out
    assert '<script>' not in out
    assert 'alert' not in out
    spoken = speakable_text(raw)
    assert 'Two people this week' in spoken
    assert 'María López' in spoken
    assert 'Juan Pérez' not in spoken


def test_screen_html_keeps_the_form_link_on_the_record_cell():
    """Chatboo puts /web# on the name/code cell. The walkie keeps it as open-odoo."""
    raw = (
        '<table><tr><th>name</th></tr><tr><td>'
        '<a href="/web#id=42&model=res.partner&view_type=form">Abogase SA</a>'
        '</td></tr></table>'
    )
    out = screen_html(raw)
    assert 'class="open-odoo"' in out
    assert '/web#id=42' in out
    assert 'model=res.partner' in out
    assert 'Abogase SA' in out
    assert 'target="_blank"' in out
    assert 'class="rec"' not in out


def test_screen_html_keeps_the_form_link_as_the_engine_writes_it():
    # The engine escapes the separator in the form URL.
    raw = (
        '<td><a href="/web#id=7&amp;model=res.partner&amp;view_type=form"'
        ' class="o_ai_namelink" target="_blank" rel="noopener">Ana</a></td>'
    )
    out = screen_html(raw)
    assert 'class="open-odoo"' in out
    assert '/web#id=7' in out
    assert 'Ana' in out
    assert 'o_ai_namelink' not in out


def test_screen_html_leaves_a_plain_link_alone():
    out = screen_html('<a href="https://patanegra.com">home</a>')
    assert 'href="https://patanegra.com"' in out
    assert 'data-model' not in out


def test_screen_html_turns_markdown_table_into_table():
    raw = (
        'Two people this week.\n'
        '| name | date |\n'
        '| --- | --- |\n'
        '| Juan Pérez | 12/03/2024 |\n'
        'María López called afterwards.'
    )
    out = screen_html(raw)
    assert '<table>' in out
    assert '<th>name</th>' in out
    assert '<td>Juan Pérez</td>' in out
    assert '|' not in out
    spoken = speakable_text(raw)
    assert 'Juan Pérez' not in spoken
    assert 'María López' in spoken


def test_screen_html_reads_the_markdown_the_engine_writes_in_prose():
    """On the phone this was showing as punctuation soup around the address."""
    raw = (
        'El correo de [ACME GRUAS, SL](/web#id=489&model=res.partner'
        '&view_type=form) es **Juan.Perez@acmegruas.example**.'
    )
    out = screen_html(raw)
    assert '<strong>Juan.Perez@acmegruas.example</strong>' in out
    # The company in the sentence is a record too, so it can be tapped.
    assert 'data-model="res.partner"' in out
    assert 'data-id="489"' in out
    assert 'ACME GRUAS, SL' in out
    assert '](' not in out
    assert '**' not in out
    assert '/web#' not in out


def test_screen_html_paints_the_card_of_a_written_record_as_a_list():
    """Dashes in a row read as a wall; the fields hang off the record line."""
    raw = (
        'Hecho.\n'
        '- Creado: **AVERIA MANDO PUENTE GRUA** (Lead/Opportunity)\n'
        '  - Nº serie: Aviso/2026/1354\n'
        '  - Cliente: HOTEL ACME\n'
    )
    out = screen_html(raw)
    assert '<ul><li>Creado: <strong>AVERIA MANDO PUENTE GRUA</strong>' in out
    assert '<ul><li>Nº serie: Aviso/2026/1354</li>' in out
    assert '<li>Cliente: HOTEL ACME</li></ul></ul>' in out
    # The bubble keeps line breaks: a stray one would open an empty line.
    assert '\n<ul>' not in out
    assert out.startswith('Hecho.<ul>')


def test_screen_html_leaves_a_dash_inside_a_sentence_alone():
    out = screen_html('Vino el lunes - y se fue.')
    assert '<ul>' not in out
    assert 'lunes - y' in out


def test_screen_html_links_a_markdown_table_record_cell():
    raw = (
        '| name | date |\n'
        '| --- | --- |\n'
        '| [Abogase SA](/web#id=42&model=res.partner&view_type=form)'
        ' | 12/03/2024 |\n'
    )
    out = screen_html(raw)
    assert 'class="open-odoo"' in out
    assert '/web#id=42' in out
    assert 'Abogase SA' in out
    assert 'class="rec"' not in out


def test_screen_html_keeps_a_web_link_and_leaves_code_alone():
    out = screen_html('See [home](https://patanegra.com) and `a ** b`.')
    assert '<a href="https://patanegra.com">home</a>' in out
    assert '<code>a ** b</code>' in out
    out = screen_html('<pre>x = a ** b</pre>')
    assert '<pre>x = a ** b</pre>' in out


def test_screen_html_drops_javascript_href():
    raw = '<p><a href="javascript:alert(1)">x</a></p>'
    out = screen_html(raw)
    assert 'javascript' not in out.lower()
    assert '<p>' in out


def test_screen_html_empty():
    assert screen_html('') == ''
    assert screen_html(None) == ''


def test_the_phone_fetches_the_picture_through_the_walkie_door():
    root = Path(__file__).resolve().parents[1]
    js = (root / 'common' / 'static' / 'src' / 'app' / 'js' / 'app.js').read_text(
        encoding='utf-8',
    )
    door = (root / 'common' / 'controllers' / 'secretary.py').read_text(
        encoding='utf-8',
    )
    assert 'function armImages' in js
    assert 'function odooImageParts' in js
    assert "fetchPicture('/secretary/image'" in js
    assert "model: got.model" in js
    assert 'function dropTwinPictures' in js
    assert "into.appendChild(img)" in js
    assert "field.type != 'binary'" in door
    assert "'/secretary/image'" in door


def test_a_picture_address_is_kept_whatever_the_model():
    """The field name is the one in the address. No list of photo columns."""
    html = screen_html(
        '<img src="/web/image/fleet.vehicle.model.brand/4/image_128" alt="seat">'
    )
    assert 'data-odoo-image="/web/image/fleet.vehicle.model.brand/4/image_128"' in html
    assert 'alt="seat"' in html
    assert 'src="/web/image/' not in html
    md = screen_html('![ana](/web/image/hr.employee/9/avatar_128)')
    assert 'data-odoo-image="/web/image/hr.employee/9/avatar_128"' in md
    bare = screen_html('Photo: /web/image/product.template/3/image_256')
    assert 'data-odoo-image="/web/image/product.template/3/image_256"' in bare
    data = screen_html('<img src="data:image/png;base64,iVBORw0KGgo=" alt="">')
    assert 'src="data:image/png;base64,iVBORw0KGgo="' in data
    assert 'javascript' not in screen_html('<img src="javascript:alert(1)">').lower()


def test_a_picture_on_another_host_goes_through_the_walkie_door():
    """The phone never calls that site: it asks Odoo, which applies the URL policy."""
    web = screen_html('<img src="https://cdn.example/logo.png?d=secret&amp;x=1" alt="logo">')
    assert 'data-remote-image="https://cdn.example/logo.png?d=secret&amp;x=1"' in web
    assert 'src="https://' not in web
    md = screen_html('![x](http://evil.example/p.gif?d=secret)')
    assert 'data-remote-image="http://evil.example/p.gif?d=secret"' in md
    assert 'src="http' not in md
    assert '<img' not in screen_html('<img src="ftp://evil.example/p.gif">')
    spoken = speakable_text('Here /web/image/hr.employee/9/avatar_128 and more.')
    assert '/web/image/' not in spoken


def test_the_remote_door_uses_the_url_policy():
    root = Path(__file__).resolve().parents[1]
    js = (root / 'common' / 'static' / 'src' / 'app' / 'js' / 'app.js').read_text(
        encoding='utf-8',
    )
    door = (root / 'common' / 'controllers' / 'secretary.py').read_text(
        encoding='utf-8',
    )
    assert "'/secretary/remote_image'" in door
    assert 'policy.may_show_remote_image' in door
    assert 'reencode_image(' in door
    assert "img[data-remote-image]" in js
    assert "fetchPicture('/secretary/remote_image'" in js


def test_a_tap_on_a_picture_opens_the_shared_viewer():
    """One viewer (pns_base), inside the app; back closes it."""
    root = Path(__file__).resolve().parents[1]
    js = (root / 'common' / 'static' / 'src' / 'app' / 'js' / 'app.js').read_text(
        encoding='utf-8',
    )
    index = (root / 'common' / 'static' / 'src' / 'app' / 'index.html').read_text(
        encoding='utf-8',
    )
    assert 'src="/pns_base/static/src/js/pns_image_viewer.js' in index
    assert 'href="/pns_base/static/src/css/pns_image_viewer.css' in index
    assert index.index('pns_image_viewer.js') < index.index('/secretary/app.js')
    assert 'function armPictureTaps' in js
    assert "enterLayer('picture')" in js
    assert "name === 'picture'" in js
    assert 'pnsImageViewer.isOpen()' in js
    for stack in ('owl1', 'owl2', 'owl3'):
        manifest = (root / 'stacks' / stack / 'pns_secretary' / '__manifest__.py').read_text(
            encoding='utf-8',
        )
        assert "'pns_base'" in manifest


def test_a_quote_in_a_link_address_stays_inside_the_address():
    """The reply is the model's, and it can carry whatever a record said."""
    out = screen_html('See [the page](https://example.com/a"onmouseover="go") now.')
    tag = out.split('<a ', 1)[1].split('>', 1)[0]
    assert tag == 'href="https://example.com/a&quot;onmouseover=&quot;go&quot;"'
    plain = screen_html('[q](https://example.com/?a=1&b=2)')
    assert 'href="https://example.com/?a=1&amp;b=2"' in plain