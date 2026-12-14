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
import { registry } from "@web/core/registry";
import { pnsPatch } from "@pns_base/js/pns_patch";
import { ListRenderer } from "@web/views/list/list_renderer";
import { Component, xml } from "@odoo/owl";
import { DropdownItem } from "@web/core/dropdown/dropdown_item";
import { _t } from "@web/core/l10n/translation";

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

class ScriptToolsCogItem extends Component {
    static template = xml`<DropdownItem onSelected.bind="openWizard"><i class="fa fa-cog me-2"></i> <t t-esc="toolsLabel"/></DropdownItem>`;
    static components = { DropdownItem };
    static props = {};

    get toolsLabel() {
        return _t("Tools");
    }

    openWizard() {
        this.env.services.action.doAction("pns_secretary.action_secretary_script_tools");
    }
}

registry.category("cogMenu").add("secretary_script_tools", {
    Component: ScriptToolsCogItem,
    groupNumber: 20,
    isDisplayed: (env) => (
        env.config.viewType === "list"
        && env.searchModel?.resModel === "secretary.script.template"
    ),
});
