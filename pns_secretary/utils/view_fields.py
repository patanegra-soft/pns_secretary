# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""The field names a view lists, read off its arch.

Typing column names into a script by hand is how a script ends up asking
for a column that was renamed two versions ago. A view of the model already
has the list, and already in an order somebody thought about.

Nothing here reaches the database or names a model: an arch in, names out.
"""
from lxml import etree

#: Odoo's own bookkeeping. On a script they would be questions nobody can
#: answer out loud.
NOT_DICTATED = (
    'id',
    'display_name',
    'create_uid',
    'create_date',
    'write_uid',
    'write_date',
    '__last_update',
)


def fields_in_arch(arch):
    """The field names a view lists, in the order it lists them.

    A field inside another field is the subview of a one2many, and those
    columns belong to the other model entirely: taken onto this script they
    would be questions about somebody else's record.

    Unparseable in, nothing out. A view this cannot read is a view with no
    fields to offer, not a screen that breaks.
    """
    if not arch:
        return []
    try:
        root = etree.fromstring(arch.encode('utf-8'))
    except Exception:
        return []
    out = []
    for node in root.iter('field'):
        if any(parent.tag == 'field' for parent in node.iterancestors()):
            continue
        name = node.get('name')
        if name and name not in NOT_DICTATED and name not in out:
            out.append(name)
    return out
