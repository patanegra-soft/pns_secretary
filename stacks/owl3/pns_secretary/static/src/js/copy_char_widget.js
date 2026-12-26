/** @odoo-module **/
/* SPDX-License-Identifier: Apache-2.0 */
// Char field with a copy button; the behaviour is pns_base's PnsCopyField.
import { registry } from "@web/core/registry";
import { PnsCopyField } from "@pns_base/js/pns_copy_field";

class SecretaryCopyCharField extends PnsCopyField {
    static template = "pns_secretary.CopyCharField";
}

registry.category("fields").add("secretary_copy_char", {
    component: SecretaryCopyCharField,
    supportedTypes: ["char"],
});
