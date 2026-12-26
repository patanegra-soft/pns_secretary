/** @odoo-module **/
/**
 * secretary_script_action_buttons.js
 *
 * Registers Tools in the native cogMenu (gear) for the
 * secretary.script.template list view in Odoo 17+. Opens the same
 * tools wizard skills use.
 *
 * The template grids keep the handle order: a click on a header
 * does not sort them.
 *
 * Legacy Odoo 14 version: secretary_script_tree_v14.js.
 *
 * SPDX-License-Identifier: Apache-2.0
 * Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
 */
import { pnsPatch } from "@pns_base/js/pns_patch";
import { ListRenderer } from "@web/views/list/list_renderer";
import { addTools } from "@pns_base/js/pns_tools";

const SCRIPT_GRIDS = new Set([
    "secretary.script.template",
    "secretary.script.template.line",
    "secretary.script.picker.line",
]);

function scriptGridModel(renderer) {
    const list = renderer.props && renderer.props.list;
    if (!list) {
        return "";
    }
    if (list.resModel) {
        return list.resModel;
    }
    const cfg = list.config || (list.model && list.model.config);
    return (cfg && cfg.resModel) || "";
}

function isScriptGrid(renderer) {
    return SCRIPT_GRIDS.has(scriptGridModel(renderer));
}

const gridPatch = {
    onClickSortColumn(...args) {
        if (isScriptGrid(this)) {
            return;
        }
        return super.onClickSortColumn(...args);
    },
    isSortable(column) {
        if (isScriptGrid(this)) {
            return false;
        }
        return super.isSortable(column);
    },
};
pnsPatch(ListRenderer.prototype, "pns_secretary.secretary_script_action_buttons", gridPatch);

addTools("secretary_script_tools", { model: "secretary.script.template", action: "pns_secretary.action_secretary_script_tools" });
