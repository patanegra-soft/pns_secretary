/** @odoo-module **/
/* SPDX-License-Identifier: Apache-2.0 */
// Billable tools: drop a PDF or a picture, or a link to one on this server.
// Odoo mail drags the icon (an svg), not the file. The link is the href on
// that card, or an open /web/content address.
import { onMounted, onWillUnmount } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { _t } from "@web/core/l10n/translation";
import {
    Many2ManyBinaryField,
    many2ManyBinaryField,
} from "@web/views/fields/many2many_binary/many2many_binary_field";

class SecretaryFileDrop extends Many2ManyBinaryField {
    static template = "pns_secretary.FileDrop";

    setup() {
        super.setup();
        this.dragHref = "";
        this.rememberDrag = (ev) => {
            const node = ev.target && ev.target.closest ? ev.target.closest("[href]") : null;
            this.dragHref = node ? this.fileUrl(node.getAttribute("href")) : "";
        };
        this.forgetDrag = () => {
            this.dragHref = "";
        };
        onMounted(() => {
            document.addEventListener("dragstart", this.rememberDrag, true);
            document.addEventListener("dragend", this.forgetDrag, true);
        });
        onWillUnmount(() => {
            document.removeEventListener("dragstart", this.rememberDrag, true);
            document.removeEventListener("dragend", this.forgetDrag, true);
        });
    }

    get dropTitle() {
        return _t("Drop PDFs or pictures here");
    }

    get dropHint() {
        return _t("or drop its link on this server");
    }

    fileUrl(raw) {
        if (!raw) {
            return "";
        }
        let url;
        try {
            url = new URL(raw, window.location.origin);
        } catch {
            return "";
        }
        if (url.origin !== window.location.origin) {
            return "";
        }
        const path = url.pathname;
        if (/^\/web\/(?:content|image)\/\d+(?:\/|$)/.test(path)) {
            return url.href;
        }
        const id = url.searchParams.get("id") || "";
        if ((path === "/web/content" || path === "/web/image") && /^\d+$/.test(id)) {
            return url.href;
        }
        return "";
    }

    urlFromDrop(transfer, remembered) {
        let found = this.fileUrl(remembered);
        if (found || !transfer) {
            return found;
        }
        const chunks = [];
        for (const kind of ["text/uri-list", "text/plain", "text/html", "URL"]) {
            try {
                chunks.push(transfer.getData(kind) || "");
            } catch {
                chunks.push("");
            }
        }
        const text = chunks.join("\n").replace(/&amp;/g, "&");
        const match = text.match(/https?:\/\/[^\s"'<>]+|\/web\/(?:content|image)[^\s"'<>]*/g) || [];
        for (const raw of match) {
            found = this.fileUrl(raw);
            if (found) {
                return found;
            }
        }
        return "";
    }

    isIcon(file) {
        const name = (file.name || "").toLowerCase();
        const type = (file.type || "").toLowerCase();
        return type === "image/svg+xml" || name.endsWith(".svg");
    }

    filename(res) {
        const header = res.headers.get("Content-Disposition") || "";
        const star = /filename\*=UTF-8''([^;]+)/i.exec(header);
        if (star) {
            try {
                return decodeURIComponent(star[1].trim());
            } catch {
                return star[1].trim();
            }
        }
        const plain = /filename="([^"]+)"/i.exec(header) || /filename=([^;]+)/i.exec(header);
        return plain ? plain[1].trim() : "";
    }

    give(input) {
        input.dispatchEvent(new Event("change", { bubbles: true }));
    }

    namedUrl(url) {
        // Without download=true, Odoo serves the file and omits its name.
        const parsed = new URL(url);
        if (!parsed.searchParams.get("download")) {
            parsed.searchParams.set("download", "true");
        }
        return parsed.href;
    }

    nameFromPath(url) {
        const parsed = new URL(url);
        const bit = decodeURIComponent(parsed.pathname.split("/").pop() || "");
        if (bit && !/^\d+$/.test(bit) && bit.includes(".")) {
            return bit;
        }
        return "";
    }

    async takeUrl(url, input) {
        try {
            const pathName = this.nameFromPath(url);
            const res = await fetch(this.namedUrl(url), { credentials: "same-origin" });
            if (!res.ok) {
                throw new Error("download");
            }
            let name = this.filename(res) || pathName;
            const blob = await res.blob();
            if ((blob.type || "").toLowerCase().startsWith("text/html")) {
                throw new Error("download");
            }
            if (!name) {
                name = (blob.type || "").includes("pdf") ? "document.pdf" : "document";
            }
            const file = new File([blob], name, { type: blob.type || "application/octet-stream" });
            const dropped = new DataTransfer();
            dropped.items.add(file);
            input.files = dropped.files;
            this.give(input);
        } catch {
            this.notification.add(_t("The file could not be downloaded."), { type: "warning" });
        }
    }

    onDragEnter(ev) {
        ev.currentTarget.classList.add("o_secretary_drop_over");
    }

    onDragOver() {}

    onDragLeave(ev) {
        ev.currentTarget.classList.remove("o_secretary_drop_over");
    }

    onDrop(ev) {
        ev.currentTarget.classList.remove("o_secretary_drop_over");
        const files = ev.dataTransfer.files;
        const remembered = this.dragHref;
        this.dragHref = "";
        // A component has no element of its own: the input sits next to the drop zone.
        const input = ev.currentTarget.parentElement.querySelector("input.o_input_file");
        if (!input) {
            return;
        }
        let real = false;
        if (files) {
            for (const file of files) {
                if (!this.isIcon(file)) {
                    real = true;
                }
            }
        }
        // A file from the explorer goes on the input as it is. Copying it
        // into a new DataTransfer throws in Chrome.
        if (real) {
            input.files = files;
            this.give(input);
            return;
        }
        const url = this.urlFromDrop(ev.dataTransfer, remembered);
        if (url) {
            this.takeUrl(url, input);
            return;
        }
        if (files && files.length) {
            this.notification.add(_t("Drop the file link instead."), {
                title: _t("That is the icon, not the file."),
                type: "warning",
            });
        }
    }
}

registry.category("fields").add("secretary_file_drop", {
    ...many2ManyBinaryField,
    component: SecretaryFileDrop,
});
