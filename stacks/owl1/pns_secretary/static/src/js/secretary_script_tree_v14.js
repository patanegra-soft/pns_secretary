/**
 * Tools button for the Secretary scripts list (Odoo 14).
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

    const ListController = require('web.ListController');
    const ListRenderer = require('web.ListRenderer');
    const { _t } = require('web.core');

    const SCRIPT_GRIDS = {
        'secretary.script.template': true,
        'secretary.script.template.line': true,
        'secretary.script.picker.line': true,
    };

    const TOOLS = {
        'secretary.script.template': {
            title: "Script Tools", action: 'pns_secretary.action_secretary_script_tools',
        },
    };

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

    ListController.include({
        renderButtons: function () {
            this._super.apply(this, arguments);

            const tools = TOOLS[this.modelName];
            if (!tools) {
                return;
            }

            if (!this.$buttons || typeof this.$buttons !== 'object' || !this.$buttons.length) {
                return;
            }

            const self = this;

            const $toolsBtn = $('<button>', {
                type: 'button',
                class: 'btn btn-secondary o_mcp_btn_sm',
                html: "<i class='fa fa-cog'></i> " + _t("Tools"),
                title: _t(tools.title),
                style: 'margin-left: 4px;',
                click: function () {
                    self.do_action(tools.action);
                },
            });

            self.$buttons.append($toolsBtn);
        },
    });
});
