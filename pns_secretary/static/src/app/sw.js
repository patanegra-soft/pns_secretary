/* SPDX-License-Identifier: Apache-2.0 */
/* Secretary PWA service worker.
 * Static shell: cache-first. Manifest and icons: network-first (branding).
 * Version query on register comes from pns_secretary.pwa_asset_version.
 *
 * The cache name is stamped by the server from these shell files and the
 * icon counter. The Odoo module version is not in it: a grid change must
 * not tell the phone there is a new app. A change in these files renames
 * the cache, and the update button still installs it without dropping
 * the service worker.
 */
const SHELL = 'secretary-shell-v{{shell_version}}';
const SHELL_URLS = [
    '/secretary/',
    '/secretary/app.css',
    '/secretary/fab-menu-layout.js',
    '/secretary/app.js',
    '/secretary/odoo.png',
];

self.addEventListener('install', function (event) {
    event.waitUntil(
        caches.open(SHELL).then(function (cache) {
            return Promise.all(SHELL_URLS.map(function (url) {
                return fetch(url, { cache: 'no-store' }).then(function (resp) {
                    if (!resp || !resp.ok) return;
                    return cache.put(url, resp);
                }).catch(function () { return null; });
            }));
        }).then(function () {
            return self.skipWaiting();
        })
    );
});

self.addEventListener('activate', function (event) {
    event.waitUntil(
        caches.keys().then(function (names) {
            return Promise.all(names.filter(function (n) {
                return n !== SHELL;
            }).map(function (n) {
                return caches.delete(n);
            }));
        }).then(function () {
            return self.clients.claim();
        })
    );
});

/** Network first. The cached copy is only for when the line does not answer.
 * A timer that served the old page first is how the orange cloud stayed. */
function fetchShell(request) {
    var path = new URL(request.url).pathname;
    return fetch(request, { cache: 'no-store' }).then(function (resp) {
        if (resp && resp.ok) {
            var copy = resp.clone();
            caches.open(SHELL).then(function (cache) {
                cache.keys().then(function (keys) {
                    return Promise.all(keys.filter(function (key) {
                        return new URL(key.url).pathname === path;
                    }).map(function (key) {
                        return cache.delete(key);
                    }));
                }).then(function () {
                    cache.put(request, copy);
                });
            }).catch(function () { /* the page already has the answer */ });
        }
        return resp;
    }).catch(function () {
        return caches.match(request, { ignoreSearch: true }).then(function (hit) {
            return hit || new Response('', { status: 504 });
        });
    });
}

self.addEventListener('fetch', function (event) {
    if (event.request.method !== 'GET') return;
    const url = new URL(event.request.url);
    const path = url.pathname;
    const liveBrand = (
        path === '/secretary/pwa/manifest'
        || path.indexOf('/secretary/pwa/icon-') === 0
        || path === '/secretary/pwa/branding'
        || path.indexOf('/secretary/sounds/') === 0
        || path === '/secretary/turn'
        || path === '/secretary/session'
        || path === '/secretary/sessions'
        || path.indexOf('/secretary/sessions/') === 0
        || path.indexOf('/secretary/verification/') === 0
        || path.indexOf('/secretary/batch/') === 0
        || path === '/secretary/android/version'
        || path === '/secretary/android/app.apk'
    );
    const liveShell = (
        path === '/secretary'
        || path === '/secretary/'
        || path === '/secretary/sw.js'
        || path.indexOf('/app.css') !== -1
        || path.indexOf('/fab-menu-layout.js') !== -1
        || path.indexOf('/app.js') !== -1
    );
    if (liveBrand) {
        event.respondWith(
            fetch(event.request).catch(function () {
                return new Response(JSON.stringify({ status: 'error', error: 'offline' }), {
                    headers: { 'Content-Type': 'application/json' },
                });
            })
        );
        return;
    }
    if (liveShell) {
        event.respondWith(fetchShell(event.request));
        return;
    }
    event.respondWith(
        caches.match(event.request, { ignoreSearch: true }).then(function (hit) {
            return hit || fetch(event.request);
        })
    );
});

function parseSseBlock(raw) {
    if (!raw) return null;
    let eventName = 'message';
    let dataStr = '';
    const lines = raw.split('\n');
    for (let i = 0; i < lines.length; i += 1) {
        const line = lines[i];
        if (line.indexOf('event:') === 0) eventName = line.slice(6).trim();
        else if (line.indexOf('data:') === 0) dataStr += line.slice(5).trim();
    }
    if (!dataStr) return null;
    try {
        const data = JSON.parse(dataStr);
        data.event = data.event || eventName;
        return data;
    } catch (e) {
        return null;
    }
}

function isTerminal(evt) {
    if (!evt) return false;
    const ev = evt.event || evt.status;
    return ev === 'done' || ev === 'error' || ev === 'cancelled'
        || evt.status === 'ok' || evt.status === 'error' || evt.status === 'cancelled';
}

function readTailDone(resp) {
    if (!resp) return Promise.resolve(null);
    const ctype = ((resp.headers && resp.headers.get('content-type')) || '').toLowerCase();
    if (ctype.indexOf('event-stream') === -1) {
        return resp.json().then(function (data) {
            return isTerminal(data) ? data : null;
        }).catch(function () { return null; });
    }
    if (!resp.body || !resp.body.getReader) return Promise.resolve(null);
    const reader = resp.body.getReader();
    const dec = new TextDecoder();
    let buf = '';
    function pump() {
        return reader.read().then(function (chunk) {
            if (chunk.done) {
                buf += dec.decode();
                const last = parseSseBlock(buf);
                return isTerminal(last) ? last : null;
            }
            buf += dec.decode(chunk.value, { stream: true });
            let sep;
            while ((sep = buf.indexOf('\n\n')) >= 0) {
                const block = buf.slice(0, sep);
                buf = buf.slice(sep + 2);
                const evt = parseSseBlock(block);
                if (isTerminal(evt)) {
                    try { reader.cancel(); } catch (e) { /* already closing */ }
                    return evt;
                }
            }
            return pump();
        });
    }
    return pump();
}

function hasForegroundClient() {
    return self.clients.matchAll({
        type: 'window',
        includeUncontrolled: true,
    }).then(function (list) {
        for (let i = 0; i < list.length; i += 1) {
            if (list[i].visibilityState === 'visible') return true;
        }
        return false;
    });
}

function showJobNote(data) {
    const title = typeof data.title === 'string' ? data.title.trim() : '';
    const body = typeof data.body === 'string' ? data.body.trim() : '';
    if (!title && !body) return Promise.resolve();
    const jobId = data.job_id;
    const tag = jobId ? ('secretary-job-' + jobId) : 'secretary-job';
    const pending = Number(data.pending_n);
    const sound = typeof data.sound === 'string' && data.sound.trim()
        ? data.sound.trim()
        : '/secretary/sounds/notification.mp3';
    const note = self.registration.showNotification(title || body, {
        body: title ? body : '',
        icon: '/secretary/pwa/icon-192',
        tag: tag,
        renotify: true,
        silent: true,
        sound: sound,
        data: { url: '/secretary/' },
    });
    const cue = self.clients.matchAll({
        type: 'window',
        includeUncontrolled: true,
    }).then(function (list) {
        for (let i = 0; i < list.length; i += 1) {
            try {
                list[i].postMessage({ type: 'play-note', sound: sound });
            } catch (e) { /* this client cannot hear */ }
        }
    });
    let badge = Promise.resolve();
    if (!isNaN(pending) && self.registration.setAppBadge) {
        badge = pending > 0
            ? self.registration.setAppBadge(pending)
            : (self.registration.clearAppBadge
                ? self.registration.clearAppBadge()
                : Promise.resolve());
    }
    return Promise.all([note, badge, cue]);
}

function noteIfAway(data) {
    return hasForegroundClient().then(function (fg) {
        if (fg) return null;
        return showJobNote(data);
    });
}

function resultNote(jobId, title, evt, sound) {
    if (!evt || evt.event === 'cancelled' || evt.status === 'cancelled') {
        return Promise.resolve();
    }
    let body = '';
    if (typeof evt.reply === 'string' && evt.reply) body = evt.reply;
    else if (typeof evt.message === 'string' && evt.message) body = evt.message;
    const name = title || '';
    if (!name && !body) return Promise.resolve();
    return noteIfAway({
        job_id: jobId,
        title: name,
        body: body,
        sound: sound,
    });
}

const watchCtl = {};

function stopWatch(jobId) {
    const ctl = watchCtl[jobId];
    if (ctl) {
        try { ctl.abort(); } catch (e) { /* already dead */ }
        delete watchCtl[jobId];
    }
}

function watchJob(data) {
    const jobId = data.job_id;
    const key = data.api_key;
    if (!jobId || !key) return Promise.resolve();
    if (watchCtl[jobId]) return Promise.resolve();
    const ctl = typeof AbortController === 'function' ? new AbortController() : null;
    watchCtl[jobId] = ctl;
    const headers = {
        'Content-Type': 'text/plain;charset=UTF-8',
        Accept: 'text/event-stream',
        'X-Mcp-Token': key,
    };
    return fetch('/secretary/turn/tail', {
        method: 'POST',
        headers: headers,
        signal: ctl ? ctl.signal : undefined,
        body: JSON.stringify({ job_id: jobId, api_key: key }),
    }).then(function (resp) {
        return readTailDone(resp);
    }).then(function (evt) {
        delete watchCtl[jobId];
        return resultNote(jobId, data.title, evt, data.sound);
    }).catch(function () {
        delete watchCtl[jobId];
    });
}

self.addEventListener('push', function (event) {
    let data = {};
    try {
        data = event.data ? event.data.json() : {};
    } catch (e) {
        data = {};
    }
    event.waitUntil(noteIfAway(data));
});

self.addEventListener('message', function (event) {
    const data = event.data || {};
    if (data.type === 'job-clear') {
        stopWatch(data.job_id);
        return;
    }
    if (data.type !== 'job-watch') return;
    event.waitUntil(watchJob(data));
});

self.addEventListener('notificationclick', function (event) {
    event.notification.close();
    event.waitUntil(
        self.clients.matchAll({
            type: 'window',
            includeUncontrolled: true,
        }).then(function (list) {
            for (let i = 0; i < list.length; i += 1) {
                if (list[i].url.indexOf('/secretary') !== -1 && list[i].focus) {
                    return list[i].focus();
                }
            }
            if (self.clients.openWindow) {
                return self.clients.openWindow('/secretary/');
            }
            return null;
        })
    );
});
