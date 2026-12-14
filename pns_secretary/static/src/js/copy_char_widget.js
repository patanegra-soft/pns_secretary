/** @odoo-module **/
/* SPDX-License-Identifier: Apache-2.0 */
import { Component } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { standardFieldProps } from "@web/views/fields/standard_field_props";
import { useService } from "@web/core/utils/hooks";
import { _t } from "@web/core/l10n/translation";

class SecretaryCopyCharField extends Component {
    static template = "pns_secretary.CopyCharField";
    static props = {
        ...standardFieldProps,
    };

    setup() {
        this.notification = useService("notification");
    }

    get value() {
        return (this.props.record.data[this.props.name] || "").trim();
    }

    async copyToClipboard() {
        if (!this.value) {
            return;
        }
        try {
            await navigator.clipboard.writeText(this.value);
            this.notification.add(_t("Copied"), { type: "success" });
        } catch {
            this.notification.add(_t("Could not copy"), { type: "danger" });
        }
    }
}

registry.category("fields").add("secretary_copy_char", {
    component: SecretaryCopyCharField,
    supportedTypes: ["char"],
});
