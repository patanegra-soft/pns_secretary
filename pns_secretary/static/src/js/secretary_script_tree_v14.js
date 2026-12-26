/**
 * Secretary scripts list (Odoo 14-15): Tools (drawn by pns_base) and the
 * script grids that keep the handle order.
 *
 * Same door as skills: the list, not Settings.
 *
 * The template grids keep the handle order. Odoo 14's tree RNG
 * rejects sortable= on a field, and still sorts a stored column
 * when a header is clicked, so the click is cut here.
 *
 * SPDX-License-Identifier: Apache-2.0
 * Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
 */
odoo.define('pns_secretary.secretary_script_tree', function (require) {
    "use strict";

    const ListRenderer = require('web.ListRenderer');
    const tools = require('pns_base.tools');
    const { _t } = require('web.core');

    const SCRIPT_GRIDS = {
        'secretary.script.template': true,
        'secretary.script.template.line': true,
        'secretary.script.picker.line': true,
    };

    tools.add('pns_secretary.secretary_script_tree', {
        model: 'secretary.script.template',
        action: 'pns_secretary.action_secretary_script_tools',
        title: function () { return _t("Script Tools"); },
    });

    function isScriptGrid(renderer) {
        const model = renderer.state && renderer.state.model;
        return Boolean(model && SCRIPT_GRIDS[model]);
    }

    ListRenderer.include({
        _renderHeaderCell: function (node) {
            const $th = this._super.apply(this, arguments);
            if (isScriptGrid(this) && $th && $th.removeClass) {
                $th.removeClass('o_column_sortable');
            }
            return $th;
        },
        _onSortColumn: function () {
            if (isScriptGrid(this)) {
                return;
            }
            return this._super.apply(this, arguments);
        },
    });
});
