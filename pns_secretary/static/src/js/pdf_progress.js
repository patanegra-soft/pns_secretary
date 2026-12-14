/** @odoo-module **/
/* SPDX-License-Identifier: Apache-2.0 */
// Create from PDF: a bar that moves while the server reads, a green box when it ends.
import { Component, onMounted, onWillUnmount } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { standardFieldProps } from "@web/views/fields/standard_field_props";
import { useService } from "@web/core/utils/hooks";
import { _t } from "@web/core/l10n/translation";

const POLL_MS = 2000;

class SecretaryPdfProgress extends Component {
    static template = "pns_secretary.PdfProgress";
    static props = {
        ...standardFieldProps,
    };

    setup() {
        this.orm = useService("orm");
        onMounted(() => this.watch());
        onWillUnmount(() => clearTimeout(this.timer));
    }

    get data() {
        return this.props.record.data;
    }

    get total() {
        return this.data.total || 0;
    }

    get done() {
        return Math.max(0, this.total - (this.data[this.props.name] || 0));
    }

    get width() {
        const pct = this.total ? Math.round((this.done * 100) / this.total) : 0;
        return `width: ${Math.max(pct, 5)}%`;
    }

    get again() {
        return this.props.record.resModel === "secretary.ticket.reread";
    }

    get lines() {
        return String(this.data.detail || this.data.result || "").split("\n").filter(Boolean);
    }

    get readingText() {
        const n = Math.min(this.done + 1, this.total);
        // A window that brings its own words (progress_reading, progress_closing) uses them.
        if (this.data.progress_reading) {
            return [n, this.total].reduce(
                (text, value) => text.replace("%s", value), this.data.progress_reading,
            );
        }
        return this.again
            ? _t("Reading photo %s of %s…", n, this.total)
            : _t("Reading file %s of %s…", n, this.total);
    }

    get closeText() {
        if (this.data.progress_closing) {
            return this.data.progress_closing;
        }
        return this.again
            ? _t("You can close this window: each billable updates as soon as its photo is read.")
            : _t("You can close this window: each billable appears in the list as soon as its file is read.");
    }

    get finishedText() {
        return _t("Finished: %s of %s files became billables.", this.data.made || 0, this.total);
    }

    watch() {
        clearTimeout(this.timer);
        const record = this.props.record;
        if (this.data.state !== "running" || !record.resId) {
            return;
        }
        this.timer = setTimeout(async () => {
            try {
                const [row] = await this.orm.read(
                    record.resModel, [record.resId], ["state", "pending", "made", "total"],
                );
                if (row && (row.state !== this.data.state || row.pending !== this.data[this.props.name])) {
                    await record.load();
                }
            } catch {
                // The next round asks again.
            }
            this.watch();
        }, POLL_MS);
    }
}

registry.category("fields").add("secretary_pdf_progress", {
    component: SecretaryPdfProgress,
    supportedTypes: ["integer"],
});
