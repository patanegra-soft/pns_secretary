/* SPDX-License-Identifier: Apache-2.0 */
// Create from PDF: a bar that moves while the server reads, a green box when it ends.
odoo.define('pns_secretary.pdf_progress', function (require) {
    "use strict";

    var AbstractField = require('web.AbstractField');
    var field_registry = require('web.field_registry');
    var core = require('web.core');
    var _t = core._t;

    var POLL_MS = 2000;

    var SecretaryPdfProgress = AbstractField.extend({
        className: 'o_field_secretary_pdf_progress',
        supportedFieldTypes: ['integer'],

        start: function () {
            this._watch();
            return this._super.apply(this, arguments);
        },

        destroy: function () {
            clearTimeout(this._timer);
            this._super.apply(this, arguments);
        },

        _watch: function () {
            var self = this;
            if (this.recordData.state !== 'running' || !this.res_id) {
                return;
            }
            this._timer = setTimeout(function () {
                self._rpc({
                    model: self.model,
                    method: 'read',
                    args: [[self.res_id], ['state', 'pending', 'made', 'total']],
                }).then(function (rows) {
                    var row = rows && rows[0];
                    // One file jumps straight to done. Painting here left
                    // the per-file lines blank; a reload brings them in,
                    // the same way a second file already did.
                    if (row && row.state === 'done') {
                        self.trigger_up('reload');
                        return;
                    }
                    if (row && (row.state !== self.recordData.state || row.pending !== self.value)) {
                        self.trigger_up('reload');
                    } else {
                        self._watch();
                    }
                }).guardedCatch(function () {
                    self._watch();
                });
            }, POLL_MS);
        },

        _render: function () {
            this.$el.empty();
            var data = this.recordData;
            var total = data.total || 0;
            var again = this.model === 'secretary.ticket.reread';
            if (data.state === 'running') {
                var done = Math.max(0, total - (this.value || 0));
                var pct = total ? Math.round((done * 100) / total) : 0;
                var reading = again ? _t('Reading photo %s of %s…') : _t('Reading file %s of %s…');
                var close = again
                    ? _t('You can close this window: each billable updates as soon as its photo is read.')
                    : _t('You can close this window: each billable appears in the list as soon as its file is read.');
                // A window that brings its own words (progress_reading, progress_closing) uses them.
                if (data.progress_reading) {
                    reading = data.progress_reading;
                }
                if (data.progress_closing) {
                    close = data.progress_closing;
                }
                var $box = $('<div>', {class: 'alert alert-info mb-2', role: 'status'});
                $box.append($('<div>', {class: 'mb-2'})
                    .append($('<i>', {class: 'fa fa-circle-o-notch fa-spin mr-2', 'aria-hidden': 'true'}))
                    .append($('<strong>').text(_.str.sprintf(reading, Math.min(done + 1, total), total))));
                $box.append($('<div>', {class: 'progress mb-2'}).append($('<div>', {
                    class: 'progress-bar progress-bar-striped progress-bar-animated',
                    role: 'progressbar',
                    style: 'width: ' + Math.max(pct, 5) + '%',
                })));
                $box.append($('<small>').text(close));
                this.$el.append($box);
                return;
            }
            if (data.state === 'done') {
                var finished = _.str.sprintf(
                    _t('Finished: %s of %s files became billables.'), data.made || 0, total,
                );
                var $done = $('<div>', {class: 'alert alert-success mb-2', role: 'status'});
                $done.append($('<div>')
                    .append($('<i>', {class: 'fa fa-check-circle mr-2', 'aria-hidden': 'true'}))
                    .append($('<strong>').text(finished)));
                var lines = String(data.detail || data.result || '').split('\n').filter(Boolean);
                if (lines.length) {
                    var $list = $('<ul>', {class: 'mb-0 mt-2'});
                    lines.forEach(function (line) {
                        $list.append($('<li>').text(line));
                    });
                    $done.append($list);
                }
                this.$el.append($done);
            }
        },
    });

    field_registry.add('secretary_pdf_progress', SecretaryPdfProgress);
    return SecretaryPdfProgress;
});
