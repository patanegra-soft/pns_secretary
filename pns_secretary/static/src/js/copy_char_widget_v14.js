/* SPDX-License-Identifier: Apache-2.0 */
// Char field: full text + copy. Never open the URL, never share.
odoo.define('pns_secretary.copy_char_widget', function (require) {
    "use strict";

    var AbstractField = require('web.AbstractField');
    var field_registry = require('web.field_registry');
    var core = require('web.core');
    var _t = core._t;

    var SecretaryCopyCharWidget = AbstractField.extend({
        className: 'o_field_secretary_copy_char',
        supportedFieldTypes: ['char'],

        _copyValue: function (value) {
            var self = this;
            if (!navigator.clipboard || !navigator.clipboard.writeText) {
                this.displayNotification({
                    type: 'danger',
                    message: _t('Could not copy'),
                });
                return;
            }
            navigator.clipboard.writeText(value).then(function () {
                self.displayNotification({
                    type: 'success',
                    message: _t('Copied'),
                });
            }).catch(function () {
                self.displayNotification({
                    type: 'danger',
                    message: _t('Could not copy'),
                });
            });
        },

        _render: function () {
            var self = this;
            this._super.apply(this, arguments);
            if (!this.$el || !this.$el.length) {
                return;
            }
            this.$el.empty();
            var value = (this.value || '').toString().trim();
            if (!value) {
                this.$el.append($('<span>', {class: 'text-muted', text: '—'}));
                return;
            }
            var $wrap = $('<span>', {class: 'o_secretary_copy_char'});
            $wrap.append($('<code>', {
                class: 'o_secretary_copy_char_text',
                text: value,
            }));
            var $btn = $('<button>', {
                type: 'button',
                class: 'o_secretary_copy_char_copy',
                title: _t('Copy to clipboard'),
                'aria-label': _t('Copy to clipboard'),
            }).append($('<i>', {class: 'fa fa-copy', 'aria-hidden': 'true'}));
            $btn.on('click', function (ev) {
                ev.preventDefault();
                ev.stopPropagation();
                self._copyValue(value);
            });
            $wrap.append($btn);
            this.$el.append($wrap);
        },
    });

    field_registry.add('secretary_copy_char', SecretaryCopyCharWidget);
    return SecretaryCopyCharWidget;
});
