# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""Walkie scripts the open-AI turn can name. Catalog from the kinds, not from words."""
import re

# ``list`` is stripped if the engine still writes it; the phone does not
# open that card — a listing stays in the reply.
# Spaces and create/update/change are the same marker with a different spelling.
_MARKER_RE = re.compile(
    r'\[\[\s*script:\s*([A-Za-z][\w.-]{0,40})\s*:\s*'
    r'(add|edit|list|create|update|change)\s*\]\]',
    re.I,
)
_WORD_RE = re.compile(r'[^\W_]+', re.UNICODE)
_OPEN_JOBS = frozenset(('add', 'edit'))
_JOB_OF = {
    'add': 'add',
    'create': 'add',
    'edit': 'edit',
    'update': 'edit',
    'change': 'edit',
    'list': 'list',
}


def _script_jobs(row):
    """Add and edit only. A listing is the engine's table, not a card."""
    jobs = []
    if row.get('make'):
        jobs.append('add')
    if row.get('edit'):
        jobs.append('edit')
    return jobs


def offered_jobs(rows):
    """``{key: frozenset(jobs)}`` from ``offered_to``. Empty keys are skipped."""
    out = {}
    for row in rows or []:
        if not isinstance(row, dict):
            continue
        key = row.get('key')
        if not isinstance(key, str):
            continue
        key = key.strip()
        if not key:
            continue
        jobs = _script_jobs(row)
        if jobs:
            out[key] = frozenset(jobs)
    return out


def catalog_block(rows):
    """Host block the engine sees this turn. Empty if nothing is offered."""
    lines = []
    for row in rows or []:
        if not isinstance(row, dict):
            continue
        key = row.get('key')
        if not isinstance(key, str) or not key.strip():
            continue
        jobs = _script_jobs(row)
        if not jobs:
            continue
        label = row.get('label') if isinstance(row.get('label'), str) else ''
        label = label.strip()
        key = key.strip()
        if label:
            lines.append('- %s %s (%s)' % (key, label, ', '.join(jobs)))
        else:
            lines.append('- %s (%s)' % (key, ', '.join(jobs)))
    if not lines:
        return ''
    return (
        'Walkie scripts: write [[script:key:job]] to open a card; '
        'it is closed until you do.\n' + '\n'.join(lines)
    )


def _words(text):
    if not isinstance(text, str):
        return []
    return [part.lower() for part in _WORD_RE.findall(text) if part]


def _has_all(wordset, needle):
    """True when every word of ``needle`` is already in the ask."""
    needed = _words(needle)
    if not needed:
        return False
    return all(part in wordset for part in needed)


def take_ask(text, rows):
    """Open add/edit from the user's words against the catalog. No lexicon.

    Names come from the kinds already offered (key, label, headings, list
    button). A listing name is not a card. Two kinds in the same sentence
    is ambiguous and opens nothing.
    """
    wordset = set(_words(text))
    if not wordset:
        return '', None
    hits = []
    for row in rows or []:
        if not isinstance(row, dict):
            continue
        key = row.get('key')
        if not isinstance(key, str):
            continue
        key = key.strip()
        if not key:
            continue
        jobs = _script_jobs(row)
        if not jobs:
            continue
        if _has_all(wordset, row.get('list')):
            continue
        label = row.get('label') if isinstance(row.get('label'), str) else ''
        if _has_all(wordset, row.get('edit_said')) and 'edit' in jobs:
            hits.append((key, 'edit', row))
            continue
        if _has_all(wordset, row.get('add_said')) and 'add' in jobs:
            hits.append((key, 'add', row))
            continue
        if (key.lower() in wordset or _has_all(wordset, label)) and 'add' in jobs:
            hits.append((key, 'add', row))
    if len(hits) != 1:
        return '', None
    key, job, row = hits[0]
    if job == 'edit':
        said = row.get('edit_said') if isinstance(row.get('edit_said'), str) else ''
    else:
        said = row.get('add_said') if isinstance(row.get('add_said'), str) else ''
    said = (said or '').strip()
    if not said:
        label = row.get('label') if isinstance(row.get('label'), str) else ''
        said = (label or '').strip()
    return said, {'key': key, 'job': job}


#: A sentence, not a document. Past this it is not a card being dictated.
_SAID_CAP = 2000


def with_what_was_said(script, said):
    """A new card opens on the sentence that asked for it.

    «A notice for Acme, the hoist is stuck» already says the customer and
    the fault. Opened without it, the card asks for both again. A change
    starts by looking the record up, so it carries no sentence.
    """
    if not isinstance(script, dict) or not script.get('key') \
            or script.get('job') not in _OPEN_JOBS:
        return None
    out = {'key': script['key'], 'job': script['job']}
    said = said.strip() if isinstance(said, str) else ''
    if said and out['job'] == 'add':
        out['said'] = said[:_SAID_CAP]
    return out


def take_open(text, allowed):
    """First add/edit marker whose key is already offered. The rest is stripped.

    A listing marker is not opened. A key that is not in the catalog is
    not opened. The marker never reaches the bubble.
    """
    if not isinstance(text, str):
        return '', None
    found = None
    jobs_of = allowed if isinstance(allowed, dict) else {}
    for match in _MARKER_RE.finditer(text):
        key, raw_job = match.group(1), match.group(2).lower()
        job = _JOB_OF.get(raw_job)
        jobs = jobs_of.get(key)
        if job and jobs and job in jobs and job in _OPEN_JOBS:
            found = {'key': key, 'job': job}
            break
    cleaned = _MARKER_RE.sub('', text)
    cleaned = re.sub(r'\n{3,}', '\n\n', cleaned).strip()
    return cleaned, found
