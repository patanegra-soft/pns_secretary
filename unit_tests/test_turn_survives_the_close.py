# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""A turn that trips on its way out still hands over what it said."""
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_CTRL = (_ROOT / 'common' / 'controllers' / 'secretary.py').read_text(
    encoding='utf-8',
)
_JOB = (
    _ROOT / 'common' / 'models' / 'secretary_turn_job.py'
).read_text(encoding='utf-8')


def test_ticket_text_follows_the_session_csv():
    """The column separator comes from the language's decimal, not a fixed one."""
    helper = _CTRL.split('def _csv_of')[1].split('def _lang_date_formats')[0]
    assert 'decimal_point' in helper
    assert "sep = ';' if decimal == ',' else ','" in helper
    assert "startswith('es')" not in helper
    assert 'csv_quote' in helper
    js = (_ROOT / 'common' / 'static' / 'src' / 'app' / 'js' / 'app.js').read_text(
        encoding='utf-8',
    )
    body = js.split('function shareText')[1].split('\n    function ')[0]
    assert 'csvConventions()' in body
    assert 'join(conv.sep)' in body
    assert 'share.table' in body
    packed = js.split('async function shareBatch')[1].split('function textPdfBytes')[0]
    assert "stem + '.txt'" in packed
    assert 'new TextEncoder().encode(text)' in packed
    assert "stem + '.json'" in packed
    assert "stem + '.pdf'" in packed
    assert 'one.share.name' in packed
    assert 'shareSum(chosen)' in packed
    assert 'card.share' in packed
    cell = js.split('function csvCell')[1].split('\n    function ')[0]
    assert 'conv.sep' in cell
    assert 'conv.quote' in cell
    assert "'\\t'" not in cell
    for gone in ('ticketTextFromFields', 'ticketPdfName', 'ticketFieldAmount', 'ticketStem',
                 'ticketSumLabel', "'_tickets_'", 'fields.total'):
        assert gone not in js


def test_a_batch_is_not_the_chat_turn():
    """Several photos queue beside the walkie. The mic stays free."""
    model = (
        _ROOT / 'common' / 'models' / 'secretary_scan_batch.py'
    ).read_text(encoding='utf-8')
    assert "_name = 'secretary.scan.batch'" in model
    assert 'def _drain' in model
    assert 'def _claim_next' in model
    assert "AND state = 'queued'" in model.split('def _claim_next')[1].split(
        'def _drain',
    )[0]
    save = model.split('def _save_read')[1].split('def _line_of')[0]
    assert "line.state != 'running'" in save
    drain = model.split('def _drain')[1].split('def _save_read')[0]
    assert 'timedelta(seconds=180)' in drain
    assert 'if stuck - stale:' in drain
    assert 'live_for_user' not in model
    js = (_ROOT / 'common' / 'static' / 'src' / 'app' / 'js' / 'app.js').read_text(
        encoding='utf-8',
    )
    start = js.split('async function startBatch')[1].split('function shrinkPhoto')[0]
    assert 'turnBusy' not in start
    assert "paintBatch('', files.length, code)" in start
    assert "postJson('/secretary/batch'" in js
    assert 'readTicket' not in js
    assert 'if (pile) addBatchPhotos(pile, files);' in js
    assert 'else startBatch(files, kind);' in js
    assert 'input.multiple = true' in js
    assert "setAttribute('multiple', 'multiple')" in js
    retry = js.split('function reshootInput()')[1].split('let reshootJob')[0]
    assert "input.id = 'ticket-reshoot'" in retry
    assert "input.accept = 'image/*'" in retry
    assert 'input.capture' not in retry
    assert "setAttribute('capture'" not in retry
    assert 'input.multiple' not in retry
    # An Android browser opens its photo picker, without a camera, unless
    # the page asks for the camera. Every way in goes through the question.
    ask = js.split('function askPhoto(')[1].split('function scanInput()')[0]
    assert "setAttribute('capture', 'environment')" in ask
    assert "removeAttribute('capture')" in ask
    assert ask.index('shellApp()') < ask.index('input.click()')
    assert js.count('askPhoto(scanInput());') == 2
    assert js.count('askPhoto(reshootInput());') == 1
    assert 'scanInput().click()' not in js
    assert 'reshootInput().click()' not in js
    assert "setAttribute('multiple'" not in retry
    assert 'function paintTicketFace' not in js
    face = js.split('function paintRowFace')[1].split('\n    function ')[0]
    assert 'paintCaptureFace(face, li, tr)' in face
    assert 'paintFaceBlocks(' in face
    assert 'function shareBatch' in js
    assert 'function zipStore' in js
    assert "'_' + word + '_' + chosen.length" in js
    assert 'shareSum(chosen)' in js
    assert "postJson('/secretary/batch/reread'" in js
    assert "postJson('/secretary/batch/drop'" in js
    assert "postJson('/secretary/batch/note'" in js
    assert 'batch_need_rows' in js
    assert 'clearBatchMarks' in js
    assert 'batch-mic' in js
    assert 'batch-tools-stack' not in js
    css = (
        _ROOT / 'common' / 'static' / 'src' / 'app' / 'css' / 'app.css'
    ).read_text(encoding='utf-8')
    shot = css.split('.batch-shot {')[1].split('.batch-thumb')[0]
    assert 'width: 36px' in shot
    tool = css.split('.batch-tool {')[1].split('.batch-reshoot,')[0]
    assert 'width: calc(var(--act) + 12px)' in tool
    cam = css.split('.batch-reshoot,')[1].split('.batch-reshoot svg')[0]
    assert 'min-width: calc(var(--act) + 8px)' in cam
    assert 'min-height: calc(var(--act) + 8px)' in cam
    icon = css.split('.batch-reshoot svg,')[1].split('.batch-reshoot svg {')[0]
    assert 'width: var(--act)' in icon
    assert 'height: var(--act)' in icon
    assert 'width: 16px' not in icon
    assert 'color: var(--muted)' in css.split(
        '.batch-line.is-posted .batch-reshoot,',
    )[1].split('.batch-reshoot.is-lock')[0]
    photo = css.split('.batch-photo {')[1].split('}')[0]
    assert 'overflow: hidden' in photo
    row = js.split('function batchRow(')[1].split('function paintBatchLine')[0]
    assert "camCell.className = 'batch-tool'" in row
    assert "micCell.className = 'batch-tool'" in row
    assert 'camCell.appendChild(cam)' in row
    assert 'micCell.appendChild(mic)' in row
    assert row.index('tr.appendChild(camCell)') < row.index('tr.appendChild(micCell)')
    assert 'frame.appendChild(cam)' not in row
    assert 'mic.hidden = locked;' in js
    assert 'mic.disabled = locked || !line.id;' in js
    assert 'cam.hidden = locked;' in js
    assert 'cam.disabled = locked;' in js
    assert 'function faceZoomed' in js
    assert "['kind', 'fecha', 'hora'" not in js
    cells = js.split('function batchRow(')[1].split('\n    function ')[0]
    assert 'armNoteClear(cell, tr)' in cells
    assert 'armNoteClear(cell, tr, false)' not in cells
    thumb = js.split("img.className = 'batch-thumb'")[1].split('frame.appendChild(img)')[0]
    assert 'showBatchFace(li, tr)' in thumb
    assert 'armNoteClear(kind, tr)' in cells
    assert 'armNoteClear(spot, tr)' in cells
    assert 'armNoteClear(note, tr)' in cells
    tap = js.split('function armNoteClear(')[1].split('\n    function ')[0]
    assert 'openAsk(cell, tr)' in tap
    assert 'showBatchFace(li, tr)' in tap
    assert 'openFace === false' not in js
    assert 'function resetFaceZoom' in js
    assert 'function consumeBack' in js
    assert "enterLayer('batch-face')" in js
    assert "name === 'batch-face'" in js.split('function onPopState')[1].split(
        'function speechLang',
    )[0]
    assert 'def reread_lines' in model
    assert 'def drop_lines' in model
    assert "fields['nota']" in model
    assert 'line.exists()' in model
    assert 'select_all' in js.split('function paintBatch(')[1].split('function applyBatch')[0]
    built = js.split('function paintBatch(')[1].split('function paintBatchTitle')[0]
    assert "wrap.className = 'table-wrap'" in built
    assert 'wrap.appendChild(table)' in built
    session = (
        _ROOT / 'common' / 'models' / 'secretary_session.py'
    ).read_text(encoding='utf-8')
    kept = session.split('def append_batch')[1].split('def _batch_ids_in_thread')[0]
    assert "'content': ''" in kept
    assert "'batch': {'id': bid, 'kind': kind}" in kept
    assert 'session.append_batch(batch.id, kind)' in _CTRL
    adopted = session.split('def adopt_batches')[1].split('def append_trace')[0]
    assert 'self.append_batch(batch.id, batch.capture_kind)' in adopted
    opened = _CTRL.split('def session_get')[1].split('def session')[0]
    assert 'adopt_batches()' in opened
    history = session.split('def history_for_engine')[1].split('def append_user')[0]
    assert "role in ('user', 'assistant') and content" in history
    paint = js.split('function paintStoredMessages')[1].split('\n    /**')[0]
    assert 'restoreBatch(m.batch.id, m.batch.kind)' in paint
    assert 'm.batch && m.batch.id' in paint
    assert 'paintStoredMessages(data.messages)' in js.split(
        'function loadSession',
    )[1].split('function tellSw')[0]
    title = js.split('function paintBatchTitle')[1].split('function applyBatch')[0]
    assert title.index('captureCard(li.dataset.capture).label') < title.index('if (!live)')
    assert title.index('if (!live)') < title.index('waitDots')
    assert "t('batch_reading'" in title
    assert 'paintBatchTitle(li, live)' in js.split('function applyBatch')[1].split(
        'function pullBatch',
    )[0]
    heard = js.split('function applyBatch')[1].split('function pullBatch')[0]
    assert 'aria-busy' in heard
    assert 'batchHeard' in heard
    assert 'batchHeard(data)' in heard
    said = js.split('function batchHeard')[1].split('function pullBatch')[0]
    assert 'resultCue(' in said and 'data.capture.ready' in said
    assert "t('tickets_ready'" not in js
    assert "playCue('ready'" in js.split('function resultCue')[1].split('function batchHeard')[0]
    css = (
        _ROOT / 'common' / 'static' / 'src' / 'app' / 'css' / 'app.css'
    ).read_text(encoding='utf-8')
    assert 'margin: 0 0 10px;' in css
    assert 'summary.draft-head .wait-dots > span' in css
    assert '.batch-table { width: 100%; }' not in css
    assert '.batch-table { width: max-content; min-width: 100%; }' in css
    assert 'function armPileThread' not in js
    assert '.batch-card .table-wrap' not in css


def test_a_settled_card_keeps_its_place_in_the_thread():
    """The number is where to find a card. The one still listening has none."""
    js = (_ROOT / 'common' / 'static' / 'src' / 'app' / 'js' / 'app.js').read_text(
        encoding='utf-8',
    )
    body = js.split('function stampCard')[1].split('function canAbortTurn')[0]
    assert 'li[data-card]' in body
    assert "classList.contains('is-wait')" in body
    assert "classList.contains('draft-card')" in body
    assert "classList.contains('assistant')" in body
    for name in (
        'paintTrace(', 'paintListResult(', 'paintBatch(',
        'addBubble(', 'fillBubble(',
    ):
        chunk = js.split('function %s' % name)[1].split('\n    function ')[0]
        assert 'stampCard(' in chunk, name
    for name in ('paintDraft',):
        chunk = js.split('function %s(' % name)[1].split('\n    function ')[0]
        assert 'stampCard(' not in chunk, name
    # The listing is the result and the form in one card, so it keeps its number.
    listed = js.split('function paintListFilter(')[1].split('\n    function ')[0]
    assert 'stampCard(' in listed


def test_the_phone_paints_the_face_it_was_given():
    """The face comes cleaned from the kind; the phone does not know its keys."""
    js = (_ROOT / 'common' / 'static' / 'src' / 'app' / 'js' / 'app.js').read_text(
        encoding='utf-8',
    )
    painter = js.split('function faceRow')[1].split('function showLive')[0]
    assert 'face-section' in painter
    assert 'cantidad' not in painter
    assert 'scan-body' not in painter


def test_a_photo_is_a_short_read():
    """The group guards the chat. A photo does not enter it: it goes to a pile."""
    # Public in utils: the capture kinds call it, never the controller's privates.
    assert 'def _read_image' not in _CTRL
    read = (_ROOT / 'common' / 'utils' / 'image_read.py').read_text(encoding='utf-8')
    assert 'def read_image(' in read
    assert 'llm_completion_for_agent' in read
    assert 'inference_audit' in read
    assert "endpoint='read_image'" in read
    assert 'disable_thinking=True' in read
    assert 'unfinished(content)' in read
    assert 'unfinished_object' not in read
    assert '_READ_IMAGE_RETRY' in read
    assert 'run_stream' not in read
    assert 'closed_job' not in _CTRL
    body = _CTRL.split('def _iter_turn')[1].split('def _session_for')[0]
    assert 'read_image(' not in body
    assert 'images' not in body
    assert '_events_until_it_breaks(_stream_turn(' in body
    assert "'/secretary/scan/" not in _CTRL
    assert "payload.get('image')" not in _CTRL.split('    def turn(self')[1].split('\n    def ')[0]
    assert 'image' not in _JOB.split('def enqueue')[1].split('\n    def ')[0]
    session = (
        _ROOT / 'common' / 'models' / 'secretary_session.py'
    ).read_text(encoding='utf-8')
    assert 'def append_scan' not in session
    assert 'scan_reply' not in session
    js = (_ROOT / 'common' / 'static' / 'src' / 'app' / 'js' / 'app.js').read_text(
        encoding='utf-8',
    )
    turn = js.split('async function sendTurn')[1].split('\n    function ')[0]
    assert 'image' not in turn
    for gone in ('function paintScan', 'function peelKind', 'TICKET_KINDS', 'is-scan-reply'):
        assert gone not in js, gone


def test_a_permission_card_is_not_thrown_away_by_a_late_crash():
    assert 'def _events_until_it_breaks' in _CTRL
    guard = _CTRL.split('def _events_until_it_breaks')[1].split(
        'def _iter_turn',
    )[0]
    assert 'for evt in stream:' in guard
    assert "yield {'event': 'broke'" in guard
    assert 'traceback.format_exc()' in guard
    body = _CTRL.split('def _iter_turn')[1]
    assert '_events_until_it_breaks(_stream_turn(' in body
    assert "ev == 'broke'" in body
    # Nothing to show is a failure; a card or a table on screen is an answer.
    assert 'failed = bool(error) or bool(trace and not acc and not cards)' in body
    assert "'trace': trace," in body


def test_a_cancel_is_read_outside_the_turn_or_it_is_never_seen():
    """The web thread writes it after this worker opened its snapshot."""
    flag = _JOB.split('def _cancel_flag')[1].split('\n    def ')[0]
    assert 'registry_of(self.env.cr.dbname).cursor()' in flag
    assert 'self.env.cr.execute' not in flag
    assert 'cancel_requested FROM secretary_turn_job' in flag


def test_a_commit_someone_else_beat_does_not_take_the_answer_with_it():
    """The reply is written afterwards on a cursor of its own."""
    assert 'def _commit_or_let_go' in _JOB
    keep = _JOB.split('def _commit_or_let_go')[1].split('\n    def ')[0]
    assert 'self.env.cr.commit()' in keep
    assert 'self.env.cr.rollback()' in keep
    body = _JOB.split('def _process')[1].split('\n    def ')[0]
    assert 'self._commit_or_let_go()' in body
    assert 'self.env.cr.commit()' not in body.split('for evt in _iter_turn')[1]
    # Closing must not depend on a transaction that may be broken.
    close = _JOB.split('def _finish_row')[1].split('\n    def ')[0]
    assert 'uid = self.env.uid' in close


def test_the_break_is_kept_where_it_can_be_read_back():
    assert 'crash_trace = fields.Text(' in _JOB
    assert 'trace=trace' in _JOB
    assert 'trace=traceback.format_exc()' in _JOB
    assert "'crash_trace': trace or False," in _JOB
    # What the phone reads is the sentence, never the traceback.
    payload = _JOB.split('def done_payload')[1].split('\n    def ')[0]
    assert 'crash_trace' not in payload
