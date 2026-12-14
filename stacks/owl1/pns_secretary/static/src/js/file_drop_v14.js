/* SPDX-License-Identifier: Apache-2.0 */
// Billable tools: drop a PDF or a picture, or a link to one on this server.
// Odoo mail drags the icon (an svg), not the file. The link is the href on
// that card, or an open /web/content address.
odoo.define('pns_secretary.file_drop', function (require) {
    "use strict";

    var relational = require('web.relational_fields');
    var field_registry = require('web.field_registry');
    var core = require('web.core');
    var _t = core._t;

    var SecretaryFileDrop = relational.FieldMany2ManyBinaryMultiFiles.extend({
        events: _.extend({}, relational.FieldMany2ManyBinaryMultiFiles.prototype.events, {
            'dragenter .o_secretary_drop': '_onDragEnter',
            'dragover .o_secretary_drop': '_onDragOver',
            'dragleave .o_secretary_drop': '_onDragLeave',
            'drop .o_secretary_drop': '_onDrop',
        }),

        start: function () {
            var self = this;
            this._dragHref = '';
            this._rememberDrag = function (ev) {
                var node = ev.target && ev.target.closest && ev.target.closest('[href]');
                self._dragHref = node ? self._fileUrl(node.getAttribute('href')) : '';
            };
            this._forgetDrag = function () {
                self._dragHref = '';
            };
            document.addEventListener('dragstart', this._rememberDrag, true);
            document.addEventListener('dragend', this._forgetDrag, true);
            return this._super.apply(this, arguments);
        },

        destroy: function () {
            document.removeEventListener('dragstart', this._rememberDrag, true);
            document.removeEventListener('dragend', this._forgetDrag, true);
            this._super.apply(this, arguments);
        },

        _render: function () {
            var self = this;
            return Promise.resolve(this._super.apply(this, arguments)).then(function () {
                self.$('.o_secretary_drop').remove();
                if (self.mode === 'readonly') {
                    return;
                }
                var $zone = $('<div>', {
                    class: 'o_secretary_drop',
                    role: 'region',
                    'aria-label': _t('Drop PDFs or pictures here'),
                });
                $zone.append($('<i>', {class: 'fa fa-download', 'aria-hidden': 'true'}));
                $zone.append($('<strong>', {text: _t('Drop PDFs or pictures here')}));
                $zone.append($('<small>', {text: _t('or drop its link on this server')}));
                var $box = self.$('.oe_fileupload');
                ($box.length ? $box : self.$el).prepend($zone);
            });
        },

        _fileUrl: function (raw) {
            if (!raw) {
                return '';
            }
            var url;
            try {
                url = new URL(raw, window.location.origin);
            } catch (err) {
                return '';
            }
            if (url.origin !== window.location.origin) {
                return '';
            }
            var path = url.pathname;
            if (/^\/web\/(?:content|image)\/\d+(?:\/|$)/.test(path)) {
                return url.href;
            }
            var id = url.searchParams.get('id') || '';
            if ((path === '/web/content' || path === '/web/image') && /^\d+$/.test(id)) {
                return url.href;
            }
            return '';
        },

        _urlFromDrop: function (transfer, remembered) {
            var self = this;
            var found = this._fileUrl(remembered);
            if (found || !transfer) {
                return found;
            }
            var chunks = [];
            ['text/uri-list', 'text/plain', 'text/html', 'URL'].forEach(function (kind) {
                try {
                    chunks.push(transfer.getData(kind) || '');
                } catch (err) {
                    chunks.push('');
                }
            });
            var text = chunks.join('\n').replace(/&amp;/g, '&');
            var match = text.match(/https?:\/\/[^\s"'<>]+|\/web\/(?:content|image)[^\s"'<>]*/g) || [];
            match.some(function (raw) {
                found = self._fileUrl(raw);
                return found;
            });
            return found;
        },

        _isIcon: function (file) {
            var name = (file.name || '').toLowerCase();
            var type = (file.type || '').toLowerCase();
            return type === 'image/svg+xml' || name.slice(-4) === '.svg';
        },

        _filename: function (res) {
            var header = res.headers.get('Content-Disposition') || '';
            var star = /filename\*=UTF-8''([^;]+)/i.exec(header);
            if (star) {
                try {
                    return decodeURIComponent(star[1].trim());
                } catch (err) {
                    return star[1].trim();
                }
            }
            var plain = /filename="([^"]+)"/i.exec(header) || /filename=([^;]+)/i.exec(header);
            return plain ? plain[1].trim() : '';
        },

        _handToInput: function (input) {
            this._onFileChanged({
                target: input,
                stopPropagation: function () {},
            });
        },

        _namedUrl: function (url) {
            // Without download=true, Odoo serves the file and omits its name.
            var parsed = new URL(url);
            if (!parsed.searchParams.get('download')) {
                parsed.searchParams.set('download', 'true');
            }
            return parsed.href;
        },

        _nameFromPath: function (url) {
            var parsed = new URL(url);
            var bit = decodeURIComponent(parsed.pathname.split('/').pop() || '');
            if (bit && !/^\d+$/.test(bit) && bit.indexOf('.') > 0) {
                return bit;
            }
            return '';
        },

        _takeUrl: function (url, input) {
            var self = this;
            var pathName = this._nameFromPath(url);
            fetch(this._namedUrl(url), {credentials: 'same-origin'}).then(function (res) {
                if (!res.ok) {
                    throw new Error('download');
                }
                var name = self._filename(res) || pathName;
                return res.blob().then(function (blob) {
                    if ((blob.type || '').toLowerCase().indexOf('text/html') === 0) {
                        throw new Error('download');
                    }
                    if (!name) {
                        name = (blob.type || '').indexOf('pdf') >= 0 ? 'document.pdf' : 'document';
                    }
                    var file = new File([blob], name, {type: blob.type || 'application/octet-stream'});
                    var dropped = new DataTransfer();
                    dropped.items.add(file);
                    input.files = dropped.files;
                    self._handToInput(input);
                });
            }).catch(function () {
                self.do_warn(_t('The file could not be downloaded.'), '');
            });
        },

        _onDragEnter: function (ev) {
            ev.preventDefault();
            ev.stopPropagation();
            $(ev.currentTarget).addClass('o_secretary_drop_over');
        },

        _onDragOver: function (ev) {
            ev.preventDefault();
            ev.stopPropagation();
        },

        _onDragLeave: function (ev) {
            ev.preventDefault();
            ev.stopPropagation();
            $(ev.currentTarget).removeClass('o_secretary_drop_over');
        },

        _onDrop: function (ev) {
            ev.preventDefault();
            ev.stopPropagation();
            $(ev.currentTarget).removeClass('o_secretary_drop_over');
            var transfer = ev.originalEvent && ev.originalEvent.dataTransfer;
            var files = transfer && transfer.files;
            var remembered = this._dragHref;
            this._dragHref = '';
            var input = this.el.querySelector('input.o_input_file');
            if (!input) {
                return;
            }
            var real = false;
            if (files) {
                for (var i = 0; i < files.length; i++) {
                    if (!this._isIcon(files[i])) {
                        real = true;
                    }
                }
            }
            // A file from the explorer goes on the input as it is. Copying it
            // into a new DataTransfer throws in Chrome.
            if (real) {
                input.files = files;
                this._handToInput(input);
                return;
            }
            var url = this._urlFromDrop(transfer, remembered);
            if (url) {
                this._takeUrl(url, input);
                return;
            }
            if (files && files.length) {
                this.do_warn(
                    _t('That is the icon, not the file.'),
                    _t('Drop the file link instead.'),
                );
            }
        },
    });

    field_registry.add('secretary_file_drop', SecretaryFileDrop);
    return SecretaryFileDrop;
});
