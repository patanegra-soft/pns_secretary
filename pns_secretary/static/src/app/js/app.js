/* SPDX-License-Identifier: Apache-2.0 */
(function () {
    const KEY = 'secretary_api_key';
    const SID = 'secretary_session_id';
    // This phone's accreditation secret. Not the walkie key: an MCP client
    // holds that one too, and it never sees this.
    const GRANT = 'secretary_grant';
    // A PIN that came in the link (#pin=), kept unspent until the installed
    // app opens: the browser tab only shows the install screen.
    const LINK_PIN = 'secretary_link_pin';
    const JOB = 'secretary_job_id';
    const BUSY = 'secretary_turn_busy';
    const SPEAK = 'secretary_speak_out';
    // Mirrored here only so the badge is not blank while the session loads.
    // Odoo owns it: every answer from the door overwrites this.
    const FLAVOUR = 'secretary_flavour';
    // The Android shell reads this one key on its way out. Odoo owns the
    // choice; this is only the handshake that shell already knows.
    const NOTE_SOUND = 'secretary_sound_note';
    const NOTE_SOUND_URL = 'secretary_sound_note_url';
    // A record half dictated used to live here, and died with the web view
    // every time Android reclaimed it. It is a row on the server now; this
    // is only here to clear what the old version left behind.
    const DRAFT = 'secretary_draft';
    // When the card last moved. Read by the app shell on its way out, so
    // it can tell a sentence still being placed from one already placed.
    const DRAFT_AT = 'secretary_draft_at';
    const DRAFT_OPEN = 'secretary_draft_open';
    // Live ticket piles. The Android shell reads this on the way out so
    // it can watch the server while the screen is off.
    const BATCHES = 'secretary_batches_live';
    // Last door, each thread this phone has opened, and the last calendar.
    // Photos stay out: a data URL does not fit, and the shell keeps those.
    const POCKET = 'secretary_pocket';
    // The card is on screen. Separate from the turn mark: that one drops
    // the moment a sentence lands, which is usually before the shell has
    // looked, and a dropped mark used to mean nobody was told what is
    // still owed.
    const SEEN = 'secretary_standalone_seen';
    const PENCIL = '<svg viewBox="0 0 24 24" aria-hidden="true" '
        + 'focusable="false"><path d="M3 17.25V21h3.75L17.8 9.94l-3.75-3.75L3 '
        + '17.25zM20.7 7.04a1 1 0 0 0 0-1.41l-2.34-2.34a1 1 0 0 0-1.41 0l-1.83 '
        + '1.83 3.75 3.75 1.83-1.83z"/></svg>';
    const LIST_ICON = '<svg viewBox="0 0 24 24" width="16" height="16" '
        + 'aria-hidden="true" focusable="false">'
        + '<rect x="3" y="5" width="3" height="3"></rect>'
        + '<rect x="8" y="6" width="13" height="2"></rect>'
        + '<rect x="3" y="11" width="3" height="3"></rect>'
        + '<rect x="8" y="12" width="13" height="2"></rect>'
        + '<rect x="3" y="17" width="3" height="3"></rect>'
        + '<rect x="8" y="18" width="13" height="2"></rect></svg>';
    const SHARE = '<svg viewBox="0 0 24 24" aria-hidden="true" '
        + 'focusable="false"><path d="M18 16.08c-.76 0-1.44.3-1.96.77L8.91 '
        + '12.7c.05-.23.09-.46.09-.7s-.04-.47-.09-.7l7.05-4.11c.54.5 1.25.81 '
        + '2.04.81 1.66 0 3-1.34 3-3s-1.34-3-3-3-3 1.34-3 3c0 .24.04.47.09.7'
        + 'L8.04 9.81C7.5 9.31 6.79 9 6 9c-1.66 0-3 1.34-3 3s1.34 3 3 3c.79 '
        + '0 1.5-.31 2.04-.81l7.12 4.16c-.05.21-.08.43-.08.65 0 1.61 1.31 '
        + '2.92 2.92 2.92s2.92-1.31 2.92-2.92-1.31-2.92-2.92-2.92z"/></svg>';
    const CAL_ICON = '<svg viewBox="0 0 24 24" aria-hidden="true" '
        + 'focusable="false"><path d="M19 4h-1V2h-2v2H8V2H6v2H5c-1.1 '
        + '0-2 .9-2 2v14c0 1.1.9 2 2 2h14c1.1 0 2-.9 2-2V6c0-1.1-.9-2-2-2zm0 '
        + '16H5V9h14v11zM7 11h5v5H7z"/></svg>';
    const TURN_CW = '<svg viewBox="0 0 24 24" aria-hidden="true" '
        + 'focusable="false" fill="none" stroke="currentColor" '
        + 'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        + '<path d="M12 6a6 6 0 0 1 6 6"/>'
        + '<path d="M15 11l3 4 3-4"/></svg>';
    const TURN_CCW = '<svg viewBox="0 0 24 24" aria-hidden="true" '
        + 'focusable="false" fill="none" stroke="currentColor" '
        + 'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        + '<path d="M12 6a6 6 0 0 0-6 6"/>'
        + '<path d="M9 11l-3 4-3-4"/></svg>';
    const CAMERA_ICON = '<svg viewBox="0 0 24 24" aria-hidden="true" '
        + 'focusable="false"><path d="M9 3L7.2 5H4c-1.1 0-2 .9-2 2v12c0 '
        + '1.1.9 2 2 2h16c1.1 0 2-.9 2-2V7c0-1.1-.9-2-2-2h-3.2L15 3H9zm3 '
        + '14a5 5 0 1 1 0-10 5 5 0 0 1 0 10z"/></svg>';
    const LOCK_ICON = '<svg viewBox="0 0 24 24" aria-hidden="true" '
        + 'focusable="false"><path d="M18 8h-1V6a5 5 0 0 0-10 0v2H6a2 2 '
        + '0 0 0-2 2v10a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V10a2 2 0 0 0-2-2zm-6 '
        + '9a2 2 0 1 1 0-4 2 2 0 0 1 0 4zm3.1-9H8.9V6a3.1 3.1 0 0 1 6.2 0v2z"/></svg>';
    const GRIP_ICON = '<svg viewBox="0 0 24 24" aria-hidden="true" '
        + 'focusable="false"><path d="M20 4H4c-1.1 0-2 .9-2 2v12c0 1.1.9 2 '
        + '2 2h16c1.1 0 2-.9 2-2V6c0-1.1-.9-2-2-2zm0 4H4V6h16v2zM4 18v-6h16v6H4z"/>'
        + '</svg>';
    const PIN_ICON = '<svg viewBox="0 0 24 24" aria-hidden="true" '
        + 'focusable="false"><path d="M12 2a7 7 0 0 0-7 7c0 5.25 7 13 7 '
        + '13s7-7.75 7-13a7 7 0 0 0-7-7zm0 9.5a2.5 2.5 0 1 1 0-5 2.5 2.5 0 0 1 0 5z"/></svg>';
    const LOUPE = '<svg viewBox="0 0 24 24" aria-hidden="true" '
        + 'focusable="false"><path d="M15.5 14h-.79l-.28-.27A6.47 6.47 0 0 0 '
        + '16 9.5 6.5 6.5 0 1 0 9.5 16c1.61 0 3.09-.59 4.23-1.57l.27.28v.79l5 '
        + '5 1.5-1.5-5-5zm-6 0C7.01 14 5 11.99 5 9.5S7.01 5 9.5 5 14 7.01 14 '
        + '9.5 11.99 14 9.5 14z"/></svg>';
    const PLUS_ICON = '<svg viewBox="0 0 24 24" aria-hidden="true" '
        + 'focusable="false" stroke="currentColor" stroke-width="2.5" '
        + 'fill="none" stroke-linecap="round">'
        + '<line x1="12" y1="6" x2="12" y2="18"></line>'
        + '<line x1="6" y1="12" x2="18" y2="12"></line></svg>';
    const REREAD_ICON = '<svg viewBox="0 0 24 24" width="18" height="18" '
        + 'stroke="currentColor" stroke-width="2" fill="none" '
        + 'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        + '<polyline points="23 4 23 10 17 10"></polyline>'
        + '<path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10"></path></svg>';
    const TRASH_ICON = '<svg viewBox="0 0 24 24" width="18" height="18" '
        + 'stroke="currentColor" stroke-width="2" fill="none" '
        + 'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        + '<polyline points="3 6 5 6 21 6"></polyline>'
        + '<path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"></path>'
        + '<path d="M10 11v6"></path><path d="M14 11v6"></path>'
        + '<path d="M9 6V4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2"></path></svg>';
    const MIC_OFF_ICON = '<svg viewBox="0 0 24 24" width="18" height="18" '
        + 'stroke="currentColor" stroke-width="2" fill="none" '
        + 'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        + '<path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z"></path>'
        + '<path d="M19 10v2a7 7 0 0 1-14 0v-2"></path>'
        + '<line x1="12" y1="19" x2="12" y2="23"></line>'
        + '<line x1="8" y1="23" x2="16" y2="23"></line>'
        + '<line x1="22" y1="2" x2="2" y2="22"></line></svg>';
    const UNLINK_ICON = '<svg viewBox="0 0 24 24" width="18" height="18" '
        + 'stroke="currentColor" stroke-width="2" fill="none" '
        + 'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        + '<g transform="rotate(-90 12 12)">'
        + '<path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"></path>'
        + '<path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"></path>'
        + '</g>'
        + '<line x1="22" y1="2" x2="2" y2="22"></line></svg>';
    const MIC_ICON = '<svg viewBox="0 0 24 24" width="18" height="18" '
        + 'stroke="currentColor" stroke-width="2" fill="none" '
        + 'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        + '<path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z"></path>'
        + '<path d="M19 10v2a7 7 0 0 1-14 0v-2"></path>'
        + '<line x1="12" y1="19" x2="12" y2="23"></line>'
        + '<line x1="8" y1="23" x2="16" y2="23"></line></svg>';
    try { localStorage.removeItem(DRAFT); } catch (e) { /* ignore */ }
    ['open', 'down', 'up', 'ready'].forEach(function (kind) {
        try { localStorage.removeItem('secretary_sound_' + kind); } catch (e) { /* ignore */ }
    });

    const els = {
        title: document.getElementById('app-title'),
        heading: document.getElementById('app-heading'),
        urlRow: document.getElementById('drawer-url'),
        host: document.getElementById('drawer-host'),
        verRow: document.getElementById('drawer-version'),
        verValue: document.getElementById('drawer-version-value'),
        appRow: document.getElementById('drawer-app'),
        appValue: document.getElementById('drawer-app-value'),
        whoUser: document.getElementById('drawer-user'),
        whoUserValue: document.getElementById('drawer-user-value'),
        whoEmail: document.getElementById('drawer-email'),
        whoEmailValue: document.getElementById('drawer-email-value'),
        icon: document.getElementById('app-icon'),
        apple: document.getElementById('app-apple-icon'),
        menu: document.getElementById('btn-menu'),
        flavour: document.getElementById('btn-flavour'),
        fab: document.getElementById('fab'),
        fabMain: document.getElementById('btn-fab'),
        back: document.getElementById('btn-back'),
        inbox: document.getElementById('btn-inbox'),
        inboxCount: document.getElementById('inbox-count'),
        session: document.getElementById('btn-session'),
        sessionName: document.getElementById('session-name'),
        edge: document.getElementById('drawer-edge'),
        drawer: document.getElementById('drawer'),
        backdrop: document.getElementById('drawer-backdrop'),
        apiKey: document.getElementById('secretary-pin'),
        dock: document.getElementById('dock'),
        pinLayer: document.getElementById('pin-layer'),
        pinBackdrop: document.getElementById('pin-backdrop'),
        pinCard: document.getElementById('pin-card'),
        acceptKey: document.getElementById('btn-accept-key'),
        cancelDoor: document.getElementById('btn-cancel-pin'),
        acceptDrawer: document.getElementById('btn-accept-drawer'),
        cancelKey: document.getElementById('btn-cancel-key'),
        changeKey: document.getElementById('btn-change-pin'),
        changeUrl: document.getElementById('btn-change-url'),
        keyStatus: document.getElementById('key-status'),
        fabLayout: document.getElementById('fab-layout'),
        cardCompact: document.getElementById('card-compact'),
        iconPx: document.getElementById('icon-px'),
        iconPxValue: document.getElementById('icon-px-value'),
        storefront: document.getElementById('storefront'),
        appShell: document.getElementById('app-shell'),
        installCard: document.getElementById('install-card'),
        linkPin: document.getElementById('link-pin'),
        linkPinValue: document.getElementById('link-pin-value'),
        installTitle: document.getElementById('install-title'),
        install: document.getElementById('btn-install'),
        appUpdate: document.getElementById('btn-app-update'),
        installStatus: document.getElementById('install-status'),
        doneCard: document.getElementById('done-card'),
        speak: document.getElementById('btn-speak'),
        replay: document.getElementById('replay'),
        replayPlay: document.getElementById('btn-replay-play'),
        replayPause: document.getElementById('btn-replay-pause'),
        replayStop: document.getElementById('btn-replay-stop'),
        clear: document.getElementById('btn-clear'),
        reset: document.getElementById('btn-hard-reset'),
        thread: document.getElementById('thread'),
        log: document.getElementById('log'),
        floatLayer: document.getElementById('float-layer'),
        floatCard: document.getElementById('float-card'),
        floatBackdrop: document.getElementById('float-backdrop'),
        live: document.getElementById('live-transcript'),
        noteHold: document.getElementById('live-note-hold'),
        hud: document.getElementById('voice-hud'),
        wave: document.getElementById('wave'),
        talk: document.getElementById('btn-talk'),
    };

    let branding = { name: 'Secretary', version: 1, ui: {} };
    let brandingReady = false;
    let recognizing = false;
    let holding = false;
    let wantStop = false;
    let micReady = false;
    let listenGen = 0;
    let turnOpen = false;
    let transcribing = false;
    let keyLocked = false;
    // Bumps when the person or the door changes. A late /session reply
    // must not paint the previous person's thread over a fresh capture.
    let sessionLoadGen = 0;
    let doorBusy = false;
    let doorWait = 0;
    let doorHeldKey = '';
    let lastDoor = { ok: false, reason: '' };
    // The version check could not be asked. Distinct from "nothing new".
    let linkDown = false;
    let drawerOpen = false;
    let drawerDrag = null;
    let layers = [];
    // A layer that went away while another sat on top of it: its history
    // entry is still there and goes with the next step back from the UI.
    const GONE = '';
    let navSkip = 0;
    let closingFromPop = false;
    let deferredPrompt = null;
    let recorder = null;
    let recChunks = [];
    let recMime = '';
    let micStream = null;
    let hearSource = null;
    let hearAnalyser = null;
    let hearBuf = null;
    let hearLevel = 0;
    let hearPhase = 0;
    let waveTimer = null;
    let sessionLabel = '';
    let lastSpoken = '';
    let playText = '';
    let lastAsked = '';
    let replayState = 'idle';
    let pieceChar = 0;
    let pieceBase = 0;
    let pieceStartedAt = 0;
    let charsPerSec = 13;
    let holdPause = false;
    let speakGen = 0;
    let cueCtx = null;
    let turnAbort = null;
    let turnBusy = false;
    let turnJobId = null;
    let turnFlight = null;
    let turnWait = null;
    let heldAudio = null;
    const marks = new Map();
    let userCancel = false;
    let pushReady = false;
    let pendingCards = [];
    let inboxOpen = false;
    // {state, code} as the server said it. Null until it said: no padlock
    // is painted on a guess, and the server refuses anyway.
    let accreditation = null;
    // A record being dictated. It lives here and nowhere else until it is
    // complete: a script left half done leaves nothing behind in Odoo.
    let draft = null;
    let listDraft = null;
    // What this Odoo says the floating button can start. Not a list kept in
    // the page: an option that cannot be created is not offered.
    let draftKinds = [];
    // Every capture kind's card: code, label, columns. ``offered`` goes on the button.
    let captureKinds = [];
    // The Calendar tool only where Odoo has the calendar app.
    let hasCalendar = false;
    // How that button opens, as this person set it. Empty is the list.
    let fabLayout = 'flat';
    let cardCompact = true;
    const ICON_PX_MIN = 18;
    const ICON_PX_MAX = 40;
    const ICON_PX_DEFAULT = 29;
    let iconPx = ICON_PX_DEFAULT;
    let sounds = {};
    // Which kind is open (index into fabShown), and the pills the solver
    // places. The geometry lives in FabMenuLayout; this only applies it.
    let fabSel = null;
    let fabShown = [];
    let fabKindEls = [];
    let fabJobEls = [];
    let fabJobsFresh = false;
    let fabJobPivot = null;
    let fabJobEpoch = 0;
    let fabWatching = false;
    // What this thread last wrote, as `{model, id, label}`. Odoo's, not the
    // page's: the pencil offers it without it having to be described again.
    let lastRecord = null;

    function on(el, ev, fn) {
        if (!el) return;
        el.addEventListener(ev, fn);
    }

    function t(key, fallback) {
        const ui = branding.ui || {};
        const value = ui[key];
        if (typeof value === 'string' && value) return value;
        return fallback || key;
    }

    function onlyText(value) {
        return typeof value === 'string' ? value : '';
    }

    function applyUi() {
        document.querySelectorAll('[data-ui]').forEach(function (el) {
            el.textContent = t(el.getAttribute('data-ui'), el.textContent);
        });
        document.querySelectorAll('[data-ui-placeholder]').forEach(function (el) {
            el.setAttribute(
                'placeholder',
                t(el.getAttribute('data-ui-placeholder'), el.getAttribute('placeholder')),
            );
        });
        document.querySelectorAll('[data-ui-aria]').forEach(function (el) {
            el.setAttribute(
                'aria-label',
                t(el.getAttribute('data-ui-aria'), el.getAttribute('aria-label')),
            );
        });
        document.querySelectorAll('[data-ui-title]').forEach(function (el) {
            el.setAttribute(
                'title',
                t(el.getAttribute('data-ui-title'), el.getAttribute('title')),
            );
        });
        paintTalk();
        paintSpeak();
        paintReplay();
        // The chip label is the session name, which no catalogue pass knows.
        paintSessionName();
        const update = els.appUpdate;
        if (update && !update.hidden) {
            paintAppUpdate(update.dataset.offer === '1');
        }
    }

    function applyLocale(data) {
        if (!data) return;
        if (data.lang) branding.lang = data.lang;
        if (data.ui && typeof data.ui === 'object') branding.ui = data.ui;
        if (data.csv && typeof data.csv === 'object') branding.csv = data.csv;
        if (branding.lang) {
            document.documentElement.lang = String(branding.lang).replace('_', '-');
        }
        applyUi();
    }

    /**
     * The phone is doing something on its own: a prompt, a transcription,
     * or a card being placed, saved or searched. Talk waits. The pencils
     * also wait while a card is the one talking. Opening the record in
     * Odoo does not.
     */
    function phoneWorking() {
        if (turnBusy || turnAbort || transcribing) return true;
        if (draft && draft.busy) return true;
        if (listDraft && listDraft.busy) return true;
        return false;
    }

    /** A card is the one Talk is speaking to. Another card waits. */
    function cardWaiting() {
        return !!(draft || listDraft);
    }

    function handsHeld() {
        return phoneWorking() || cardWaiting();
    }

    function paintHands() {
        const on = handsHeld();
        // A notice or list is open: save or cancel. A ticket pile is not
        // that kind of card; photos still go in.
        const fabOff = cardWaiting();
        if (fabOff && els.fab && els.fab.classList.contains('is-open')) {
            setFabOpen(false);
        }
        if (els.fabMain) els.fabMain.disabled = fabOff;
        document.querySelectorAll('.edit-pencil, .list-refine').forEach(function (btn) {
            btn.disabled = btn.classList.contains('list-pencil')
                ? pencilBlocked(btn)
                : on;
        });
        syncCardLayer();
    }

    function talkShut() {
        return flavourNow() === 'plain' && !draft && !listDraft && !noteRec;
    }

    function paintTalk() {
        const working = phoneWorking();
        // AI on or off, the speaker mute, a note armed, the mic open or
        // closed: every one of those ends here. A caller that only flips
        // its own class leaves «Listening…» and the bar from the last take.
        if (talkShut() && recognizing) {
            abortRecord();
            return;
        }
        const hearing = !!recognizing;
        if (els.talk) {
            // A script on screen is asking for values, and that is dictated
            // in either mode: without AI the microphone is closed, not gone.
            // Both words are already on the button and the class picks one:
            // written in from here, the pill would be as wide as whichever
            // mode it happens to be in.
            const off = talkShut();
            els.talk.classList.toggle('is-on', hearing);
            els.talk.classList.toggle('is-busy', working && !noteRec);
            els.talk.classList.toggle('is-off', off);
            els.talk.disabled = noteRec ? false : (off || working);
        }
        paintHands();
        paintTalkToken();
        paintListenChrome(hearing);
    }

    /**
     * The card Talk is aimed at. One at a time: an edit stacked on a
     * list takes it, and the list keeps the rows but not the word.
     */
    function paintTalkToken() {
        document.querySelectorAll('.has-talk').forEach(function (el) {
            el.classList.remove('has-talk');
        });
        document.querySelectorAll('.talk-token').forEach(function (el) {
            el.remove();
        });
        const card = (noteRec && noteRec.li)
            ? noteRec.li
            : (draft
                ? document.getElementById('draft-card')
                : (listDraft ? document.getElementById('list-filter') : null));
        if (!card) return;
        const mark = document.createElement('span');
        mark.className = 'talk-token';
        mark.setAttribute('aria-hidden', 'true');
        card.appendChild(mark);
        card.classList.add('has-talk');
    }

    function speakOut() {
        try {
            return localStorage.getItem(SPEAK) !== '0';
        } catch (e) {
            return true;
        }
    }

    /**
     * Which of the two apps this is. The door decides —it is who spends—
     * and what is kept here is only so the badge has something to paint
     * before the session answers.
     */
    function savedFlavour() {
        try {
            return localStorage.getItem(FLAVOUR) === 'plain' ? 'plain' : 'ai';
        } catch (e) {
            return 'ai';
        }
    }

    function flavourNow() {
        // No link: the same as the badge switched off by hand. The saved
        // choice stays put and comes back with the network.
        if (phoneDown() || linkDown) return 'plain';
        return savedFlavour();
    }

    let flavourAllowed = true;

    function paintFlavour(mode, allowed, keep) {
        if (!els.flavour) return;
        const ai = mode !== 'plain';
        if (!keep) {
            try { localStorage.setItem(FLAVOUR, ai ? 'ai' : 'plain'); } catch (e) { /* ignore */ }
        }
        if (allowed !== undefined) flavourAllowed = !!allowed;
        els.flavour.hidden = false;
        els.flavour.classList.toggle('is-off', !ai);
        els.flavour.classList.toggle('is-fixed', !flavourAllowed);
        els.flavour.setAttribute('aria-pressed', ai ? 'true' : 'false');
        els.flavour.setAttribute('aria-disabled', flavourAllowed ? 'false' : 'true');
        const label = ai
            ? t('flavour_ai', 'With AI')
            : t('flavour_plain', 'Without AI');
        els.flavour.setAttribute('aria-label', label);
        els.flavour.setAttribute('title', label);
        paintTalk();
    }

    /** Offline looks like AI off, and the tap does nothing until the link returns. */
    function paintFlavourLink() {
        if (!els.flavour) return;
        if (!(phoneDown() || linkDown)) {
            paintFlavour(savedFlavour(), flavourAllowed);
            return;
        }
        els.flavour.hidden = false;
        els.flavour.classList.toggle('is-off', true);
        els.flavour.classList.toggle('is-fixed', true);
        els.flavour.setAttribute('aria-pressed', 'false');
        els.flavour.setAttribute('aria-disabled', 'true');
        const label = t('flavour_plain', 'Without AI');
        els.flavour.setAttribute('aria-label', label);
        els.flavour.setAttribute('title', label);
        paintTalk();
    }

    /**
     * The floating button over the dock. It opens the same two ways of
     * starting a record in both modes; what each one does is not here yet.
     */
    function setFabOpen(on) {
        if (!els.fab) return;
        const was = els.fab.classList.contains('is-open');
        els.fab.classList.toggle('is-open', on);
        if (els.fabMain) {
            els.fabMain.setAttribute('aria-expanded', on ? 'true' : 'false');
        }
        // Closed, no kind is left holding its three open: reopening the
        // round one would show a kind somebody chose a conversation ago.
        if (!on) {
            fabSel = null;
            layoutFab();
            dropFabJobsSoon();
            if (was && !closingFromPop) leaveLayer('fab');
            return;
        }
        layoutFab();
        if (!was) enterLayer('fab');
    }

    function applyFlavour(data) {
        const card = data || {};
        const mode = card.flavour || savedFlavour();
        if (card.ai_allowed !== undefined) flavourAllowed = !!card.ai_allowed;
        if (phoneDown() || linkDown) {
            try {
                localStorage.setItem(FLAVOUR, mode === 'plain' ? 'plain' : 'ai');
            } catch (e) { /* ignore */ }
            paintFlavourLink();
            return;
        }
        paintFlavour(mode, flavourAllowed);
    }

    async function toggleFlavour() {
        if (!els.flavour || els.flavour.classList.contains('is-fixed')) return;
        const wanted = els.flavour.classList.contains('is-off') ? 'ai' : 'plain';
        // Painted first so the tap answers now; the door has the last word.
        paintFlavour(wanted, true);
        try {
            const res = await postJson('/secretary/flavour', { flavour: wanted });
            if (res && res.flavour) paintFlavour(res.flavour, !!res.ai_allowed);
        } catch (e) {
            paintFlavour(wanted === 'ai' ? 'plain' : 'ai', true);
        }
    }

    function setSpeakOut(on) {
        try {
            localStorage.setItem(SPEAK, on ? '1' : '0');
        } catch (e) { /* ignore */ }
        paintSpeak();
        paintTalk();
        if (!on) haltSpeech();
    }

    function paintSpeak() {
        if (!els.speak) return;
        const on = speakOut();
        els.speak.classList.toggle('is-off', !on);
        els.speak.setAttribute('aria-pressed', on ? 'true' : 'false');
        const label = on
            ? t('speak_on', 'Speak replies')
            : t('speak_off', 'Do not speak replies');
        els.speak.setAttribute('aria-label', label);
        els.speak.setAttribute('title', label);
        const onIcon = els.speak.querySelector('.speak-on');
        const offIcon = els.speak.querySelector('.speak-off');
        if (onIcon) onIcon.hidden = !on;
        if (offIcon) offIcon.hidden = on;
        paintReplay();
    }

    function paintReplay() {
        const voice = speakOut();
        const has = !!replayBody() && voice;
        if (els.replay) els.replay.classList.toggle('is-off', !voice);
        if (els.replayPlay) {
            els.replayPlay.disabled = !has;
            els.replayPlay.classList.toggle('is-on', has && replayState === 'playing');
        }
        if (els.replayPause) {
            els.replayPause.disabled = !has || replayState !== 'playing';
            els.replayPause.classList.toggle('is-on', has && replayState === 'paused');
        }
        if (els.replayStop) {
            els.replayStop.disabled = !has || replayState === 'idle';
        }
    }

    function rememberSpoken(text) {
        const body = onlyText(text).trim();
        if (body) lastSpoken = body;
        paintReplay();
    }

    function plainReply(html) {
        // A detached div still loads <img> and fires onerror. A parsed
        // document does neither.
        const doc = new DOMParser().parseFromString(onlyText(html), 'text/html');
        return onlyText(doc.body ? doc.body.textContent : '').replace(/\s+/g, ' ').trim();
    }

    function replayBody() {
        return lastSpoken;
    }

    function resetSpeechPos() {
        pieceChar = 0;
        pieceBase = 0;
        pieceStartedAt = 0;
        holdPause = false;
    }

    function isSpeaking() {
        return replayState === 'playing';
    }

    function nowMs() {
        return (window.performance && performance.now()) || Date.now();
    }

    function snapSpeechWord(text, index) {
        if (index <= 0) return 0;
        if (index >= text.length) return text.length;
        if (text.charAt(index) === ' ') {
            while (index < text.length && text.charAt(index) === ' ') index += 1;
            return index;
        }
        const prev = text.lastIndexOf(' ', index);
        if (prev === -1) return 0;
        return prev + 1;
    }

    function markSpeechPos() {
        const full = playText || lastSpoken || '';
        if (!full || !pieceStartedAt) return;
        const elapsed = (nowMs() - pieceStartedAt) / 1000;
        if (elapsed < 0.2) return;
        const guessed = pieceBase + Math.floor(elapsed * charsPerSec);
        pieceChar = snapSpeechWord(full, Math.min(full.length, Math.max(pieceChar, guessed)));
        pieceStartedAt = 0;
    }

    function haltSpeech() {
        speakGen += 1;
        resetSpeechPos();
        if (window.speechSynthesis) window.speechSynthesis.cancel();
        replayState = 'idle';
        paintReplay();
    }

    function replayPlay() {
        if (!speakOut()) return;
        const body = replayBody();
        if (!body) return;
        if (replayState === 'paused' && playText === body) {
            holdPause = false;
            speakGen += 1;
            speakPiece(false);
            return;
        }
        playText = body;
        resetSpeechPos();
        speakGen += 1;
        speakPiece(true);
    }

    function replayPause() {
        if (!speakOut() || replayState !== 'playing') return;
        if (!window.speechSynthesis) return;
        holdPause = true;
        markSpeechPos();
        window.speechSynthesis.cancel();
        replayState = 'paused';
        paintReplay();
    }

    function isStandalone() {
        return window.matchMedia('(display-mode: standalone)').matches
            || window.navigator.standalone === true;
    }

    function forgetLocalPerson() {
        sessionLoadGen += 1;
        try { localStorage.removeItem(SID); } catch (e) { /* ignore */ }
        try { localStorage.removeItem(JOB); } catch (e) { /* ignore */ }
        try { localStorage.removeItem(BUSY); } catch (e) { /* ignore */ }
        try { localStorage.removeItem(DRAFT); } catch (e) { /* ignore */ }
        try { localStorage.removeItem(DRAFT_AT); } catch (e) { /* ignore */ }
        try { localStorage.removeItem(DRAFT_OPEN); } catch (e) { /* ignore */ }
        try { localStorage.removeItem(BATCHES); } catch (e) { /* ignore */ }
        try { localStorage.removeItem(POCKET); } catch (e) { /* ignore */ }
        try {
            Object.keys(batchWatch).forEach(function (id) { stopBatchWatch(id); });
        } catch (e) { /* the queue is not up yet */ }
        turnJobId = 0;
        sessionLabel = '';
        if (els.log) els.log.innerHTML = '';
        paintSessionName('');
        try { closeDraft(true); } catch (e) { /* no card open */ }
        try { closeList(true); } catch (e) { /* no list open */ }
    }

    function wipeDeviceSecrets() {
        try { localStorage.removeItem(KEY); } catch (e) { /* ignore */ }
        try { localStorage.removeItem(SID); } catch (e) { /* ignore */ }
        try { localStorage.removeItem(JOB); } catch (e) { /* ignore */ }
        try { localStorage.removeItem(BUSY); } catch (e) { /* ignore */ }
        try { localStorage.removeItem(SPEAK); } catch (e) { /* ignore */ }
        try { localStorage.removeItem(SEEN); } catch (e) { /* ignore */ }
        try { localStorage.removeItem(DRAFT); } catch (e) { /* ignore */ }
        try { localStorage.removeItem(DRAFT_AT); } catch (e) { /* ignore */ }
        try { localStorage.removeItem(DRAFT_OPEN); } catch (e) { /* ignore */ }
        try { localStorage.removeItem(POCKET); } catch (e) { /* ignore */ }
        try { localStorage.removeItem(NOTE_SOUND); } catch (e) { /* ignore */ }
        try { sessionStorage.removeItem('secretary_installed_here'); } catch (e) { /* ignore */ }
    }

    function storedJob() {
        try {
            const n = parseInt(localStorage.getItem(JOB), 10);
            return n > 0 ? n : 0;
        } catch (e) {
            return 0;
        }
    }

    function persistJob(id) {
        const n = parseInt(id, 10);
        if (!(n > 0)) return;
        try { localStorage.setItem(JOB, String(n)); } catch (e) { /* ignore */ }
    }

    function forgetJob() {
        const id = turnJobId || storedJob();
        if (id) tellSw({ type: 'job-clear', job_id: id });
        turnJobId = null;
        try { localStorage.removeItem(JOB); } catch (e) { /* ignore */ }
        markTurnClosed();
    }

    /**
     * The turn gets its number from the server, and until then there is
     * nothing to watch from the outside. This mark covers that gap: it is on
     * from the moment the button is released until the reply settles.
     */
    function markTurnOpen() {
        try { localStorage.setItem(BUSY, '1'); } catch (e) { /* ignore */ }
    }

    function markTurnClosed() {
        try { localStorage.removeItem(BUSY); } catch (e) { /* ignore */ }
    }

    function rememberStandalone() {
        if (!isStandalone()) return;
        try { localStorage.setItem(SEEN, '1'); } catch (e) { /* ignore */ }
    }

    function updatingApp() {
        try {
            return sessionStorage.getItem('secretary_app_update') === '1';
        } catch (e) {
            return false;
        }
    }

    function wipeIfChromeSeesUninstall() {
        // An update reloads the page. That is not the app being removed,
        // and it must not forget which session this phone was in.
        if (updatingApp()) return;
        if (isStandalone()) return;
        if (localStorage.getItem(SEEN) !== '1') return;
        wipeDeviceSecrets();
    }

    function justInstalled() {
        try {
            return sessionStorage.getItem('secretary_installed_here') === '1';
        } catch (e) {
            return false;
        }
    }

    function paintGate() {
        rememberStandalone();
        const app = isStandalone();
        const done = justInstalled();
        if (els.storefront) els.storefront.hidden = app;
        if (els.appShell) els.appShell.hidden = !app;
        if (els.installCard) els.installCard.hidden = app || done;
        if (els.doneCard) els.doneCard.hidden = app || !done;
        if (els.dock) els.dock.hidden = !app;
        paintLinkPin();
    }

    function apiKey() {
        return (localStorage.getItem(KEY) || '').trim();
    }

    function typedPin(value) {
        const text = (value || '').trim();
        if (!text || /[^0-9\s\-]/.test(text)) return '';
        const digits = text.replace(/[^0-9]/g, '');
        if (digits.length < 4 || digits.length > 12) return '';
        return digits;
    }

    /**
     * ``#pin=`` from the link, kept and wiped from the address bar. The
     * fragment never reaches the server, so it is in no access log.
     */
    function takeLinkPin() {
        const match = /(?:^#|&)pin=([^&]*)/.exec(location.hash || '');
        if (!match) return;
        let raw = '';
        try { raw = decodeURIComponent(match[1]); } catch (e) { raw = ''; }
        const pin = typedPin(raw);
        if (pin) {
            try { localStorage.setItem(LINK_PIN, pin); } catch (e) { /* ignore */ }
        }
        try {
            history.replaceState(history.state, '', location.pathname + location.search);
        } catch (e) { /* old webview */ }
    }

    function linkPin() {
        try { return localStorage.getItem(LINK_PIN) || ''; } catch (e) { return ''; }
    }

    function paintLinkPin() {
        if (!els.linkPin) return;
        const pin = isStandalone() ? '' : linkPin();
        els.linkPin.hidden = !pin;
        if (els.linkPinValue) els.linkPinValue.textContent = pin.replace(/(.{4})/g, '$1 ').trim();
    }

    /** The installed app spends the PIN the link brought, as if typed. */
    function spendLinkPin() {
        const pin = linkPin();
        if (!pin) return false;
        try { localStorage.removeItem(LINK_PIN); } catch (e) { /* ignore */ }
        showKey();
        if (els.apiKey) els.apiKey.value = pin;
        acceptKey();
        return true;
    }

    function headers() {
        const key = apiKey();
        // Odoo 14 treats application/json as JSON-RPC and never calls type=http.
        const h = { 'Content-Type': 'text/plain;charset=UTF-8' };
        if (key) {
            h['X-Mcp-Token'] = key;
            h['X-MCP-API-Key'] = key;
            h.Authorization = 'Bearer ' + key;
        }
        let grant = '';
        try { grant = localStorage.getItem(GRANT) || ''; } catch (e) { /* ignore */ }
        if (grant) h['X-Grant'] = grant;
        return h;
    }

    function errorText(data, resp) {
        const code = onlyText(data && data.error);
        if (code === 'pin_blocked') {
            return t('pin_blocked', 'Too many PIN attempts from this network. Try again later.');
        }
        if (code === 'pin_no_desk') {
            return t('pin_no_desk', 'Could not give the key for this PIN. Try again in a moment.');
        }
        if (code === 'pin_mismatch') {
            return t('pin_mismatch', 'This PIN no longer matches the API key. Ask for a new PIN.');
        }
        if (code === 'pin_no_key') {
            return t('pin_no_key', 'This account has no API key yet.');
        }
        if (code === 'api_key_required') {
            return t('bad_key', 'This API key or PIN is not valid.');
        }
        if (code === 'session_missing') {
            return t('session_missing', 'This conversation is not on the server. Ask again.');
        }
        const msg = onlyText(data && data.message) || code;
        if (msg) return msg;
        const wrapped = data && data.error && typeof data.error === 'object'
            ? data.error
            : null;
        if (wrapped) {
            const inner = onlyText(wrapped.message)
                || onlyText(wrapped.data && wrapped.data.message);
            if (inner) return inner;
        }
        if (resp && !resp.ok) {
            return t('error', 'Error') + ' ' + resp.status;
        }
        return t('error', 'Error');
    }

    function doorFailText() {
        if (lastDoor.reason === 'bad_key') {
            return t('bad_key', 'This API key or PIN is not valid.');
        }
        if (lastDoor.reason === 'pin_blocked') {
            return t('pin_blocked', 'Too many PIN attempts from this network. Try again later.');
        }
        if (lastDoor.reason === 'pin_no_desk') {
            return t('pin_no_desk', 'Could not give the key for this PIN. Try again in a moment.');
        }
        if (lastDoor.reason === 'pin_mismatch') {
            return t('pin_mismatch', 'This PIN no longer matches the API key. Ask for a new PIN.');
        }
        if (lastDoor.reason === 'pin_no_key') {
            return t('pin_no_key', 'This account has no API key yet.');
        }
        if (lastDoor.reason === 'network') {
            return t('network_error', 'Network error');
        }
        if (lastDoor.reason === 'need_key') {
            return t('need_key', 'Paste an API key or a temporary PIN first.');
        }
        if (lastDoor.detail) return lastDoor.detail;
        return t('error', 'Error');
    }

    /** The shell reported no network. A WebView onLine flag is not that. */
    function phoneDown() {
        if (window.__secretaryLink === false) return true;
        try {
            const app = window.AndroidApp;
            if (app && typeof app.link === 'function') return app.link() === '0';
        } catch (e) { /* a browser, or a shell from before this report */ }
        return false;
    }

    function sayOffline() {
        showLive(t('need_link', 'This needs a connection.'));
    }

    /** A script, a map, a record link: the screen stays, and this is said. */
    function scriptBlocked() {
        if (!phoneDown() && !linkDown) return false;
        sayOffline();
        return true;
    }

    function scrollThread() {
        const box = els.thread;
        if (!box) return;
        box.scrollTop = box.scrollHeight;
    }

    /**
     * The finger stays glued after a card is painted or taken off.
     *
     * A choice list inside the card is its own scroller, and setting
     * scrollTop while Talk still has the pointer leaves Android latched
     * to that. Picking a session rebuilds the log and the drag works
     * again. Dropping the scroller for one frame is the same cure.
     */
    function unstickThread() {
        const box = els.thread;
        if (!box) return;
        const active = document.activeElement;
        if (active && active.blur && box.contains(active)) {
            try { active.blur(); } catch (e) { /* old webview */ }
        }
        const y = box.scrollTop;
        box.style.overflowY = 'hidden';
        void box.offsetHeight;
        box.style.overflowY = '';
        if (box.scrollTop !== y) box.scrollTop = y;
    }

    function paintHtml(el, html) {
        if (!el) return;
        el.textContent = '';
        const body = onlyText(html);
        if (!body) return;
        el.innerHTML = body;
        armDatePickers(el);
        armImages(el);
    }

    /**
     * A picture in the reply is an address. Odoo serves it to a logged-in
     * browser; this phone asks the walkie door, which already has the key.
     * A data URI and a web address are already a picture.
     */
    function odooImageParts(path) {
        const found = /^\/web\/image\/([^/]+)\/(\d+)\/(.+)$/.exec(path || '');
        if (!found) return null;
        return {
            model: found[1],
            id: found[2],
            field: decodeURIComponent(found[3]),
        };
    }

    /** A walkie photo address. The key is not on it. '' when this is some other picture. */
    function doorPhotoPath(url) {
        const path = String(url || '').split('?')[0];
        if (/\/secretary\/scan\/\d+\/\d+$/.test(path)) return path;
        if (/\/secretary\/batch\/\d+\/line\/\d+$/.test(path)) return path;
        return '';
    }

    /** Bytes of a walkie photo. The key goes in the header, and the address stays clean. */
    function loadDoorPhoto(url) {
        const path = doorPhotoPath(url);
        if (!path) return Promise.resolve(url || '');
        return fetch(path, {
            method: 'POST',
            headers: headers(),
            body: JSON.stringify({ api_key: apiKey() }),
        }).then(function (resp) {
            if (!resp.ok) return '';
            return resp.blob();
        }).then(function (blob) {
            return blob ? URL.createObjectURL(blob) : '';
        }).catch(function () { return ''; });
    }

    /** The picture behind a walkie door, as an address this page can show. '' if none. */
    function fetchPicture(path, body) {
        body.api_key = apiKey();
        return fetch(path, {
            method: 'POST',
            headers: headers(),
            body: JSON.stringify(body),
        }).then(function (resp) {
            if (!resp.ok) return null;
            return resp.blob();
        }).then(function (blob) {
            return blob ? URL.createObjectURL(blob) : '';
        }).catch(function () { return ''; });
    }

    function paintPicture(img, job) {
        return job.then(function (url) {
            if (!url || !img.isConnected) return;
            img.src = url;
            img.setAttribute('data-image-ok', '1');
        });
    }

    /**
     * A picture from another site comes through the walkie door too: Odoo
     * fetches it if the URL policy allows that host. The cell stays empty
     * otherwise.
     */
    function armImages(el) {
        armPictureTaps(el);
        const odoo = Array.prototype.slice.call(
            el.querySelectorAll('img[data-odoo-image]'),
        ).map(function (img) {
            const got = odooImageParts(img.getAttribute('data-odoo-image'));
            if (!got) return Promise.resolve();
            return paintPicture(img, fetchPicture('/secretary/image', {
                model: got.model,
                id: got.id,
                field: got.field,
            }));
        });
        const remote = Array.prototype.slice.call(
            el.querySelectorAll('img[data-remote-image]'),
        ).map(function (img) {
            return paintPicture(img, fetchPicture('/secretary/remote_image', {
                url: img.getAttribute('data-remote-image'),
            }));
        });
        Promise.all(odoo.concat(remote)).then(function () {
            dropTwinPictures(el);
        });
    }

    /**
     * The same picture at its largest size, if the field in the address
     * says a size. The door answers 404 when the record has no such field
     * and the thumbnail stays.
     */
    function largerPicture(img) {
        const got = odooImageParts(img.getAttribute('data-odoo-image'));
        const sized = got && /^(.+)_(\d+)$/.exec(got.field);
        if (!sized || Number(sized[2]) >= 1920) return null;
        return fetchPicture('/secretary/image', {
            model: got.model,
            id: got.id,
            field: sized[1] + '_1920',
        });
    }

    /** A tap on a picture in the reply opens it full screen, inside the app. */
    function armPictureTaps(el) {
        if (el._pictureTaps) return;
        el._pictureTaps = true;
        el.addEventListener('click', function (ev) {
            const viewer = window.pnsImageViewer;
            const shot = viewer && viewer.optionsFor(ev.target);
            if (!shot) return;
            ev.preventDefault();
            ev.stopPropagation();
            const big = largerPicture(ev.target);
            enterLayer('picture');
            viewer.open({
                src: shot.src,
                full: big,
                alt: shot.alt,
                onClose: function () {
                    if (big) big.then(function (url) { if (url) URL.revokeObjectURL(url); });
                    if (!closingFromPop) leaveLayerFromUi();
                },
            });
        }, true);
    }

    /**
     * The same record sometimes arrives as two picture columns. The one
     * that loaded takes the place of the earlier column, the one that was
     * asked first. The later copy goes.
     */
    function dropTwinPictures(el) {
        el.querySelectorAll('table').forEach(function (table) {
            const rows = Array.prototype.slice.call(table.querySelectorAll('tr'));
            if (rows.length < 2) return;
            const width = rows[0].children.length;
            function cell(row, index) {
                return row.children[index];
            }
            function recordOf(td) {
                if (!td) return '';
                const img = td.querySelector('img[data-odoo-image]');
                const got = img && odooImageParts(img.getAttribute('data-odoo-image'));
                return got ? got.model + '/' + got.id : '';
            }
            function loaded(index) {
                return rows.slice(1).some(function (row) {
                    const td = cell(row, index);
                    const img = td && td.querySelector('img[data-image-ok="1"]');
                    return !!img;
                });
            }
            const drop = [];
            for (let left = 0; left < width; left += 1) {
                for (let right = left + 1; right < width; right += 1) {
                    let same = false;
                    rows.slice(1).forEach(function (row) {
                        const a = recordOf(cell(row, left));
                        const b = recordOf(cell(row, right));
                        if (a && a === b) same = true;
                    });
                    if (!same) continue;
                    const leftOk = loaded(left);
                    const rightOk = loaded(right);
                    if (leftOk && !rightOk) drop.push(right);
                    else if (rightOk && !leftOk) {
                        rows.slice(1).forEach(function (row) {
                            const into = cell(row, left);
                            const from = cell(row, right);
                            const img = from && from.querySelector('img[data-image-ok="1"]');
                            if (!into || !img) return;
                            into.textContent = '';
                            into.appendChild(img);
                        });
                        drop.push(right);
                    }
                }
            }
            drop.filter(function (index, at, all) {
                return all.indexOf(index) === at;
            }).sort(function (a, b) { return b - a; }).forEach(function (index) {
                rows.forEach(function (row) {
                    const td = cell(row, index);
                    if (td) td.remove();
                });
            });
        });
    }

    /**
     * A day is the one thing on this screen the microphone cannot be trusted
     * with: the transcriber that mangles names also mangles numbers. When the
     * walkie asks for one it leaves a slot here, and the phone opens the
     * picker it already has. Choosing the day answers the question.
     */
    function armDatePickers(el) {
        const slots = el.querySelectorAll('.ask-date[data-ask="date"]');
        if (!slots.length) return;
        // The question above was already answered; only the last one is live.
        document.querySelectorAll('.ask-date-field').forEach(function (old) {
            old.disabled = true;
        });
        slots.forEach(function (slot) {
            const label = (slot.textContent || '').trim();
            slot.textContent = '';
            if (label) {
                const name = document.createElement('span');
                name.className = 'ask-date-label';
                name.textContent = label;
                slot.appendChild(name);
            }
            const field = document.createElement('input');
            field.type = 'date';
            field.className = 'ask-date-field';
            if (label) field.setAttribute('aria-label', label);
            slot.appendChild(field);
            on(field, 'change', function () {
                if (!field.value) return;
                field.disabled = true;
                offerTurn(field.value);
            });
        });
    }

    function markKey(model, id) {
        return model + ':' + id;
    }

    function dropMarks() {
        marks.clear();
    }

    function markedRefs() {
        return Array.from(marks.values());
    }

    function markedLabels() {
        return markedRefs().map(function (ref) { return ref.label; })
            .filter(function (label) { return !!label; });
    }

    function spokenFromRow(row) {
        const speak = onlyText(row && row.speak).trim();
        if (speak) return speak;
        const raw = onlyText(row && row.content);
        if (!raw || raw.indexOf('<') !== -1) return '';
        return raw.trim();
    }

    /**
     * A name the noise turned into another word cannot be fixed by saying it
     * louder, so what the user said keeps a pencil. The card sends a new
     * sentence: the thread is what happened, and it is not rewritten.
     */
    function paintSaid(li, body) {
        const said = document.createElement('span');
        said.className = 'said';
        said.textContent = body;
        li.appendChild(said);
        const pencil = document.createElement('button');
        pencil.type = 'button';
        pencil.className = 'bubble-edit';
        pencil.setAttribute('aria-label', t('edit_said', 'Edit what I said'));
        pencil.innerHTML = PENCIL;
        pencil.addEventListener('click', function () {
            showEdit(said.textContent || '');
        });
        li.appendChild(pencil);
    }

    function addBubble(role, text, asHtml) {
        const body = onlyText(text);
        if (!els.log || !body) return null;
        const li = document.createElement('li');
        li.className = role;
        if (asHtml && role === 'assistant') paintHtml(li, body);
        else if (role === 'user') paintSaid(li, body);
        else {
            li.textContent = body;
            if (role === 'assistant') li.classList.add('is-plain');
        }
        els.log.appendChild(li);
        if (role === 'assistant') armAiShare(li);
        stampCard(li);
        scrollThread();
        return li;
    }

    function waitDots(label) {
        const dots = document.createElement('span');
        dots.className = 'wait-dots';
        dots.setAttribute('aria-busy', 'true');
        if (label) dots.setAttribute('aria-label', label);
        for (let i = 0; i < 3; i += 1) {
            dots.appendChild(document.createElement('span'));
        }
        return dots;
    }

    /**
     * A settled card in the thread, counted in paint order.
     * The one still listening has no number. Neither does the sentence
     * the user just said.
     */
    function stampCard(li) {
        if (!li || !li.classList || !els.log) return;
        if (!li.classList.contains('assistant')) return;
        if (li.classList.contains('is-wait') || li.classList.contains('draft-card')) return;
        if (!li.dataset.card) {
            li.dataset.card = String(els.log.querySelectorAll('li[data-card]').length + 1);
        }
        let mark = li.querySelector('.card-num');
        if (!mark) {
            mark = document.createElement('span');
            mark.className = 'card-num';
        }
        mark.textContent = '#' + li.dataset.card;
        const head = li.querySelector('summary.draft-head, h3.draft-head');
        const host = head || li;
        if (host.firstChild !== mark) host.insertBefore(mark, host.firstChild);
        const next = mark.nextSibling;
        if (!next || next.nodeType !== 3 || next.textContent.charAt(0) !== ' ') {
            host.insertBefore(document.createTextNode(' '), mark.nextSibling);
        }
    }

    function canAbortTurn() {
        return typeof AbortController === 'function';
    }

    function hideFloat() {
        inboxOpen = false;
        if (els.floatCard) els.floatCard.innerHTML = '';
        if (els.floatLayer) {
            els.floatLayer.hidden = true;
            els.floatLayer.removeAttribute('data-mode');
            els.floatLayer.style.height = '';
        }
    }

    /**
     * The card floats over a page that owns the whole screen, so the keyboard
     * would sit on top of it. What is left above the keys is the visual
     * viewport, and that is how tall the layer may be.
     */
    function fitKeyboard() {
        if (!els.floatLayer) return;
        const vv = window.visualViewport;
        const editing = els.floatLayer.getAttribute('data-mode') === 'edit';
        if (!vv || !editing || els.floatLayer.hidden) {
            els.floatLayer.style.height = '';
            return;
        }
        els.floatLayer.style.height = Math.round(vv.height) + 'px';
    }

    /** The sentence again, as text, for the words voice keeps getting wrong. */
    function showEdit(said) {
        const text = onlyText(said).trim();
        if (!text) return;
        const box = document.createElement('div');
        box.className = 'edit-box';
        const h = document.createElement('h2');
        h.textContent = t('edit_send', 'Edit and send');
        box.appendChild(h);
        const area = document.createElement('textarea');
        area.className = 'edit-text';
        // The card stretches to what is free; this is only the floor for a
        // host that ignores the stylesheet.
        area.rows = 8;
        area.value = text;
        box.appendChild(area);
        const row = document.createElement('div');
        row.className = 'row';
        const send = document.createElement('button');
        send.type = 'button';
        send.className = 'yes';
        send.textContent = t('send', 'Send');
        send.addEventListener('click', function () {
            const next = (area.value || '').trim();
            dismissFloat();
            if (!next) return;
            if (turnBusy || turnAbort) replaceTurn(next);
            else offerTurn(next);
        });
        const no = document.createElement('button');
        no.type = 'button';
        no.className = 'no';
        no.textContent = t('cancel', 'Cancel');
        no.addEventListener('click', dismissFloat);
        // Sending a message, not confirming a dialog: on a phone the send
        // button sits on the right, under the thumb, as in any chat.
        row.appendChild(no);
        row.appendChild(send);
        box.appendChild(row);
        showFloat(box, 'edit');
        fitKeyboard();
        // Inside the tap that opened the card, so Android brings the keyboard
        // up with it. The caret waits at the end, where a name usually is.
        try {
            area.focus();
            area.setSelectionRange(area.value.length, area.value.length);
        } catch (e) { /* old webview */ }
    }

    function floatOpen() {
        return !!(els.floatLayer && !els.floatLayer.hidden);
    }

    function keyLayerOpen() {
        return !!(els.pinLayer && !els.pinLayer.hidden);
    }

    function enterLayer(name) {
        // Whatever opens next was asked for over the menu, which is done.
        if (name !== 'fab' && layers[layers.length - 1] === 'fab') setFabOpen(false);
        layers.push(name);
        try { history.pushState({ secretary: name }, ''); } catch (e) { /* old webview */ }
        paintBack();
    }

    function leaveLayerFromUi() {
        if (!layers.length) return;
        layers.pop();
        let steps = 1;
        while (layers.length && layers[layers.length - 1] === GONE) {
            layers.pop();
            steps += 1;
        }
        navSkip += 1;
        try { history.go(-steps); } catch (e) { navSkip -= 1; }
        paintBack();
    }

    /** Closed from the UI: its step back goes now, or with the one above. */
    function leaveLayer(name) {
        const at = layers.lastIndexOf(name);
        if (at < 0) return;
        if (at === layers.length - 1) leaveLayerFromUi();
        else layers[at] = GONE;
        paintBack();
    }

    function canGoBack() {
        if (layers.some(function (name) { return name !== GONE; })) return true;
        if (window.pnsImageViewer && window.pnsImageViewer.isOpen()) return true;
        return !!document.querySelector('tr.batch-line.is-spot');
    }

    /**
     * The phone's own back, drawn under the round button. The Android
     * shell has the real one and iOS has none; both walk the same stack.
     */
    function paintBack() {
        if (!els.back) return;
        const show = !shellApp() && canGoBack();
        els.back.hidden = !show;
        document.body.classList.toggle('has-back', show);
    }

    /** A notice or list waiting for Save or Cancel is a step back too. */
    function syncCardLayer() {
        const want = cardWaiting();
        const has = layers.indexOf('card') !== -1;
        if (want && !has) {
            // The card is in the thread, under any dialog already open. The
            // history entry is only a step to count, so it can go on top.
            layers.unshift('card');
            try { history.pushState({ secretary: 'card' }, ''); } catch (e) { /* old webview */ }
            paintBack();
        } else if (!want && has && !closingFromPop) {
            leaveLayer('card');
        }
    }

    function askCancelCard() {
        if (phoneWorking()) return;
        if (draft && !draft.listing) askCancelDraft();
        else if (listDraft) askCancelList();
    }

    function dismissFloat() {
        if (!floatOpen()) return;
        hideFloat();
        if (!closingFromPop) leaveLayerFromUi();
    }

    function showFloat(node, mode) {
        if (!els.floatLayer || !els.floatCard) return;
        const was = floatOpen();
        els.floatCard.innerHTML = '';
        if (node) els.floatCard.appendChild(node);
        if (mode) els.floatLayer.setAttribute('data-mode', mode);
        else els.floatLayer.removeAttribute('data-mode');
        els.floatLayer.hidden = false;
        if (!was) enterLayer(mode || 'float');
        else if (layers.length) layers[layers.length - 1] = mode || 'float';
    }

    function askConfirm(title, onYes) {
        const card = document.createElement('div');
        const h = document.createElement('h2');
        h.textContent = title;
        card.appendChild(h);
        const row = document.createElement('div');
        row.className = 'row';
        const no = document.createElement('button');
        no.type = 'button';
        no.className = 'no';
        no.textContent = t('cancel', 'Cancel');
        no.addEventListener('click', dismissFloat);
        const yes = document.createElement('button');
        yes.type = 'button';
        yes.className = 'yes';
        yes.textContent = t('accept', 'Accept');
        yes.addEventListener('click', function () {
            dismissFloat();
            onYes();
        });
        row.appendChild(no);
        row.appendChild(yes);
        card.appendChild(row);
        showFloat(card, 'cancel');
    }

    function askNoted(title) {
        const card = document.createElement('div');
        const h = document.createElement('h2');
        h.textContent = title;
        card.appendChild(h);
        const row = document.createElement('div');
        row.className = 'row';
        const ok = document.createElement('button');
        ok.type = 'button';
        ok.className = 'yes';
        ok.textContent = t('accept', 'Accept');
        ok.addEventListener('click', dismissFloat);
        row.appendChild(ok);
        card.appendChild(row);
        showFloat(card, 'cancel');
    }

    function abortTurnNow() {
        userCancel = true;
        if (!turnAbort) return;
        try { turnAbort.abort(); } catch (e) { /* already dead */ }
    }

    function cancelTurn() {
        if (!turnAbort && !turnJobId) return;
        const card = document.createElement('div');
        const h = document.createElement('h2');
        h.textContent = t('cancel_generation', 'Cancel generation?');
        card.appendChild(h);
        const p = document.createElement('p');
        p.textContent = t(
            'cancel_generation_body',
            'The response in progress will be stopped. Any text received so far may be kept in the chat.',
        );
        card.appendChild(p);
        const row = document.createElement('div');
        row.className = 'row';
        const yes = document.createElement('button');
        yes.type = 'button';
        yes.className = 'yes';
        yes.textContent = t('yes_cancel', 'Yes, cancel');
        const no = document.createElement('button');
        no.type = 'button';
        no.className = 'no';
        no.textContent = t('keep_waiting', 'Keep waiting');
        row.appendChild(no);
        row.appendChild(yes);
        card.appendChild(row);
        yes.addEventListener('click', function () {
            dismissFloat();
            if (turnJobId) {
                postJson('/secretary/turn/cancel', { job_id: turnJobId });
            }
            abortTurnNow();
        });
        no.addEventListener('click', dismissFloat);
        showFloat(card, 'cancel');
    }

    function setWaitStatus(li, label) {
        if (!li) return;
        const el = li.querySelector('.wait-label');
        const text = onlyText(label);
        if (el && text) el.textContent = text;
    }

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

    async function readSse(resp, onEvent) {
        if (!resp.body || !resp.body.getReader) {
            throw new Error('no-stream');
        }
        const reader = resp.body.getReader();
        const dec = new TextDecoder();
        let buf = '';
        while (true) {
            const chunk = await reader.read();
            if (chunk.done) {
                buf += dec.decode();
                break;
            }
            buf += dec.decode(chunk.value, { stream: true });
            let sep;
            while ((sep = buf.indexOf('\n\n')) >= 0) {
                const block = buf.slice(0, sep);
                buf = buf.slice(sep + 2);
                const evt = parseSseBlock(block);
                if (evt) onEvent(evt);
            }
        }
        if (buf) {
            const evt = parseSseBlock(buf);
            if (evt) onEvent(evt);
        }
    }

    function addWaitBubble() {
        if (!els.log) return null;
        const li = document.createElement('li');
        li.className = 'assistant is-wait';
        li.setAttribute('aria-busy', 'true');
        const row = document.createElement('div');
        row.className = 'wait-row';
        const thinking = t('thinking', 'Thinking…');
        row.appendChild(waitDots(thinking));
        const label = document.createElement('span');
        label.className = 'wait-label';
        label.textContent = thinking;
        row.appendChild(label);
        const cancel = document.createElement('button');
        cancel.type = 'button';
        cancel.className = 'wait-cancel';
        cancel.textContent = t('cancel', 'Cancel');
        cancel.addEventListener('click', cancelTurn);
        row.appendChild(cancel);
        li.appendChild(row);
        els.log.appendChild(li);
        scrollThread();
        return li;
    }

    function fillBubble(li, text, asHtml) {
        if (!li) return;
        li.classList.remove('is-wait');
        li.removeAttribute('aria-busy');
        if (asHtml) paintHtml(li, text);
        else li.textContent = onlyText(text);
        if (li.classList.contains('assistant')) armAiShare(li);
        stampCard(li);
        scrollThread();
    }

    function pileSpot(lines) {
        let place = '';
        let where = '';
        const rows = lines || [];
        for (let i = rows.length - 1; i >= 0; i -= 1) {
            if (!rows[i] || !rows[i].place) continue;
            place = rows[i].place;
            where = rows[i].where || '';
            break;
        }
        return { place: place, where: where };
    }

    function placePair(url) {
        if (!url) return null;
        const match = /query=([-0-9.]+),([-0-9.]+)/.exec(String(url));
        if (!match) return null;
        return { href: String(url), text: match[1] + ', ' + match[2] };
    }

    function placeLink(url) {
        const pair = placePair(url);
        if (!pair) return null;
        const link = document.createElement('a');
        link.className = 'place-link';
        link.href = pair.href;
        link.target = '_blank';
        link.rel = 'noopener';
        link.textContent = pair.text;
        on(link, 'click', function (ev) { ev.stopPropagation(); });
        return link;
    }

    function faceRow(label, value) {
        const row = document.createElement('p');
        row.className = 'face-row';
        const name = document.createElement('span');
        name.className = 'face-key';
        name.textContent = label == null ? '' : String(label);
        const shown = document.createElement('span');
        shown.className = 'face-val';
        shown.textContent = value == null ? '' : String(value);
        row.appendChild(name);
        row.appendChild(shown);
        return row;
    }

    function faceLine(cells) {
        const row = document.createElement('p');
        row.className = 'face-line';
        ['face-qty', 'face-item', 'face-money'].forEach(function (name, index) {
            const bit = document.createElement('span');
            bit.className = name;
            bit.textContent = cells[index] == null ? '' : String(cells[index]);
            row.appendChild(bit);
        });
        return row;
    }

    /** The opened row as its kind wrote it: a title, rows, the pin, sections and lines. */
    function paintFaceBlocks(box, blocks, place) {
        blocks.forEach(function (block) {
            if (!block || typeof block !== 'object') return;
            if (Array.isArray(block.rows) || Array.isArray(block.lines)) {
                const section = document.createElement('section');
                section.className = 'face-section';
                const head = document.createElement('h4');
                head.className = 'face-head';
                head.textContent = block.title || '';
                section.appendChild(head);
                (block.rows || []).forEach(function (row) {
                    if (row) section.appendChild(faceRow(row.label, row.text));
                });
                (block.lines || []).forEach(function (cells) {
                    if (Array.isArray(cells)) section.appendChild(faceLine(cells));
                });
                box.appendChild(section);
                return;
            }
            if (block.place) {
                const where = placeLink(place);
                if (!where) return;
                const row = faceRow(block.place, '');
                row.querySelector('.face-val').appendChild(where);
                box.appendChild(row);
                return;
            }
            if (block.label != null) {
                box.appendChild(faceRow(block.label, block.text));
                return;
            }
            if (block.title) {
                const title = document.createElement('p');
                title.className = 'face-title';
                title.textContent = block.title;
                box.appendChild(title);
            }
        });
    }

    function showLive(text) {
        if (!els.live) return;
        const body = onlyText(text);
        els.live.textContent = body;
        els.live.hidden = !body;
        syncVoiceHud();
    }

    function showLiveWait(label) {
        if (!els.live) return;
        els.live.textContent = '';
        els.live.appendChild(waitDots(label));
        els.live.hidden = false;
        syncVoiceHud();
    }

    function liveHasWait() {
        return !!(els.live && els.live.querySelector('.wait-dots'));
    }

    function syncVoiceHud() {
        if (!els.hud) return;
        const liveOn = !!(els.live && !els.live.hidden && (
            onlyText(els.live.textContent) || liveHasWait()
        ));
        els.hud.hidden = !(waveTimer || liveOn);
    }

    async function postJson(url, body, signal) {
        const payload = Object.assign({ api_key: apiKey() }, body || {});
        try {
            const sid = localStorage.getItem(SID);
            if (sid && !payload.session_id) payload.session_id = sid;
        } catch (e) { /* ignore */ }
        const resp = await fetch(url, {
            method: 'POST',
            headers: headers(),
            body: JSON.stringify(payload),
            signal: signal || undefined,
        });
        return resp.json();
    }

    /**
     * What the server said about this phone's accreditation. A secret
     * comes only with a row just opened, and is kept for every call after.
     */
    function takeAccreditation(info) {
        if (!info || !info.state) return;
        if (info.secret) {
            try { localStorage.setItem(GRANT, String(info.secret)); } catch (e) { /* ignore */ }
        }
        accreditation = { state: String(info.state), code: onlyText(info.code) };
        paintLocks();
    }

    function phoneLocked() {
        return !!accreditation && accreditation.state !== 'accredited';
    }

    /** The padlock on whatever writes in Odoo: the tray chip, Accept, the Odoo button. */
    function paintLocks() {
        const locked = phoneLocked();
        const hint = locked
            ? t('locked_hint', 'Not accredited: tap to see the code')
            : '';
        const marks = [];
        if (els.inbox) marks.push(els.inbox);
        document.querySelectorAll('.batch-odoo, .inbox-actions .yes').forEach(
            function (node) { marks.push(node); },
        );
        marks.forEach(function (node) {
            node.classList.toggle('is-locked', locked);
            if (locked) node.setAttribute('data-locked', hint);
            else node.removeAttribute('data-locked');
        });
    }

    async function refreshAccreditation() {
        if (!apiKey()) return null;
        try {
            const data = await postJson('/secretary/accreditation', {});
            if (data && data.status === 'ok') takeAccreditation(data.accreditation);
        } catch (e) { /* offline: the padlock stays as it was */ }
        return accreditation;
    }

    /**
     * Why Accept and the Odoo button are shut, and the code to accredit
     * this phone with. The AI, lists, notes and photos go on as before.
     */
    function showAccreditation() {
        const card = document.createElement('div');
        card.className = 'grant-card';
        const h = document.createElement('h2');
        h.textContent = t('locked_title', 'This phone is not accredited yet');
        card.appendChild(h);
        const p = document.createElement('p');
        p.textContent = t(
            'locked_body',
            'Until an AI administrator accredits it, it asks the AI, takes notes and photos and prepares cards, but it does not accept changes or send anything to Odoo. Ask for it with this code (Odoo, Approving devices):',
        );
        card.appendChild(p);
        const code = onlyText(accreditation && accreditation.code).trim();
        if (code) {
            const big = document.createElement('p');
            big.className = 'grant-code';
            big.textContent = code;
            card.appendChild(big);
        }
        const state = document.createElement('p');
        state.className = 'state';
        card.appendChild(state);
        const row = document.createElement('div');
        row.className = 'row';
        const close = document.createElement('button');
        close.type = 'button';
        close.className = 'no';
        close.textContent = t('locked_close', 'Close');
        const check = document.createElement('button');
        check.type = 'button';
        check.className = 'yes';
        check.textContent = t('locked_check', 'Check again');
        row.appendChild(close);
        row.appendChild(check);
        card.appendChild(row);
        close.addEventListener('click', function () { dismissFloat(); });
        check.addEventListener('click', async function () {
            state.textContent = t('confirming', 'Confirming…');
            await refreshAccreditation();
            if (!phoneLocked()) {
                dismissFloat();
                addBubble('assistant', t('accredited_now', 'This phone is accredited.'));
                return;
            }
            showAccreditation();
            const again = els.floatCard && els.floatCard.querySelector('.grant-card .state');
            if (again) again.textContent = t('locked_still', 'Not accredited yet.');
        });
        showFloat(card, 'grant');
    }

    function paintAppBadge(n) {
        if (!navigator.setAppBadge) return;
        try {
            if (n > 0) navigator.setAppBadge(n);
            else if (navigator.clearAppBadge) navigator.clearAppBadge();
        } catch (e) { /* old webview */ }
    }

    function paintInbox() {
        const n = pendingCards.length;
        if (els.inboxCount) {
            els.inboxCount.textContent = String(n);
            els.inboxCount.hidden = n < 1;
        }
        paintAppBadge(n);
    }

    function rememberCard(card) {
        if (!card || !card.verification_id) return;
        const id = card.verification_id;
        for (let i = 0; i < pendingCards.length; i += 1) {
            if (pendingCards[i].verification_id === id) {
                pendingCards[i] = card;
                return;
            }
        }
        pendingCards.push(card);
    }

    function setPendingCards(items) {
        pendingCards = [];
        (items || []).forEach(rememberCard);
        paintInbox();
        if (inboxOpen) showInbox();
    }

    function mergePendingCards(items) {
        (items || []).forEach(rememberCard);
        paintInbox();
        if (inboxOpen) showInbox();
    }

    function inboxChecked() {
        const out = [];
        if (!els.floatCard) return out;
        els.floatCard.querySelectorAll('.inbox-item input[type="checkbox"]').forEach(
            function (box) {
                if (!box.checked) return;
                const id = box.getAttribute('data-vid');
                pendingCards.forEach(function (card) {
                    if (card.verification_id === id) out.push(card);
                });
            },
        );
        return out;
    }

    function markInbox(mode) {
        if (!els.floatCard) return;
        els.floatCard.querySelectorAll('.inbox-item input[type="checkbox"]').forEach(
            function (box) {
                if (mode === 'all') box.checked = true;
                else if (mode === 'none') box.checked = false;
                else box.checked = !box.checked;
            },
        );
    }

    async function resolveMarked(action, state, preset) {
        // The reject dialog replaces the list, so the ticks are gone by the
        // time «Yes, reject» is pressed. Taken then, the selection is empty
        // and the press does nothing. The list hands over what was marked.
        const cards = preset || inboxChecked();
        if (!cards.length) {
            if (state) state.textContent = t('no_selection', 'Mark at least one.');
            return;
        }
        if (action !== 'cancel' && phoneLocked()) {
            showAccreditation();
            return;
        }
        if (state) state.textContent = t('confirming', 'Confirming…');
        let ok = 0;
        let told = 0;
        let sid = localStorage.getItem(SID) || null;
        for (let i = 0; i < cards.length; i += 1) {
            let res = null;
            try {
                // Accepting takes this phone's accreditation (headers);
                // rejecting cannot write anything and needs none.
                res = await postJson(
                    action === 'cancel'
                        ? '/secretary/verification/cancel'
                        : '/secretary/verification/confirm',
                    {
                        verification_id: cards[i].verification_id,
                        session_id: sid,
                    },
                );
            } catch (e) { /* the outcome below says so */ }
            if (res && res.error === 'not_accredited') {
                takeAccreditation(res.accreditation);
                showAccreditation();
                await loadPending();
                return;
            }
            if (res && res.session_id) sid = String(res.session_id);
            noteWritten(res);
            // Answered, so the script that was waiting on it is over: it
            // stops taking corrections and the microphone goes back to
            // whichever mode this is.
            let closed = false;
            if (res && res.trace) {
                paintTrace(res.trace, true);
                closed = true;
            }
            if (draft && draft.sent && draft.card === cards[i].verification_id) {
                if (!closed && action !== 'cancel') {
                    closed = await tellDraftDone(res);
                }
                releaseDraft();
            }
            if (res && res.success !== false) ok += 1;
            if (closed) told += 1;
            else if (showOutcome(res)) told += 1;
        }
        if (sid) localStorage.setItem(SID, sid);
        dismissFloat();
        if (!told) {
            const key = action === 'cancel' ? 'cancelled_n' : 'accepted_n';
            const fallback = action === 'cancel' ? 'Cancelled: %s' : 'Accepted: %s';
            addBubble('assistant', t(key, fallback).replace('%s', String(ok)));
        }
        await loadPending();
    }

    /**
     * The script became a record: say which one, and nothing else.
     *
     * The long card the engine writes answers a sentence nobody knew the
     * shape of. Here the shape was on screen the whole time —it is the
     * script— so repeating it reads the user their own dictation back,
     * with the one new thing (the reference the instance just gave it)
     * buried in the middle. False when there is no line to say, and the
     * ordinary outcome is printed instead.
     */
    async function tellDraftDone(res) {
        if (!draft || !draft.id) return false;
        const made = (res && res.records) || [];
        const last = made.length ? made[made.length - 1] : null;
        let data = null;
        try {
            data = await postJson('/secretary/draft/done', {
                draft_id: draft.id,
                model: last ? last.model : '',
                record_id: last ? last.id : 0,
            });
        } catch (e) {
            return false;
        }
        const line = onlyText(data && data.text).trim();
        const trace = data && data.trace;
        if (!data || data.status !== 'ok' || !line) return false;
        if (data.session_id) {
            try { localStorage.setItem(SID, String(data.session_id)); } catch (e) { /* ignore */ }
        }
        if (trace) paintTrace(trace, true);
        else {
            const li = addBubble('assistant', line);
            const link = openOdooLink(data.record);
            if (li && link) li.appendChild(link);
            rememberSpoken(line);
        }
        return true;
    }

    /** The record that write produced, kept the way the server keeps it. */
    function noteWritten(res) {
        const rows = (res && res.records) || [];
        if (!rows.length) return;
        const last = rows[rows.length - 1];
        if (!last || !last.model || !last.id) return;
        lastRecord = {
            model: last.model,
            id: last.id,
            label: last.name || '',
        };
    }

    /**
     * What the server says happened: its own sentence, already kept in the
     * thread, plus the records it wrote — to point at, or to open in Odoo.
     * A bare count told the user nothing: a failed write looked like a done
     * one. Returns false when there is nothing to tell.
     */
    function showOutcome(res) {
        if (!res) {
            addBubble('assistant', t('network_error', 'Network error'));
            return true;
        }
        let line = onlyText(res.user_ack_message).trim();
        if (!line && res.success === false) {
            const why = onlyText(res.error).trim();
            line = why ? t('error', 'Error') + ': ' + why : t('error', 'Error');
        }
        if (!line) return false;
        const made = Array.isArray(res.records) ? res.records : [];
        // The server already painted the card of what it wrote; the plain
        // text is only there for a host that cannot show HTML.
        const card = onlyText(res.ack_html).trim();
        const li = card
            ? addBubble('assistant', card, true)
            : addBubble('assistant', line);
        if (li && made.length) {
            const chips = recordChips(made);
                if (chips) li.appendChild(chips);
        }
        const spoken = onlyText(res.reply_speak).trim();
        if (spoken) rememberSpoken(spoken);
        return true;
    }

    function recordChips(rows) {
        const box = document.createElement('p');
        box.className = 'made';
        rows.forEach(function (row) {
            const model = onlyText(row && row.model).trim();
            const id = Number(row && row.id);
            if (!model || !(id > 0)) return;
            const where = '/web#id=' + id
                + '&model=' + encodeURIComponent(model)
                + '&view_type=form';
            const chip = document.createElement('span');
            chip.className = 'rec';
            chip.setAttribute('data-model', model);
            chip.setAttribute('data-id', String(id));
            chip.textContent = onlyText(row.name).trim() || (model + ' #' + id);
            box.appendChild(chip);
            const out = document.createElement('a');
            out.className = 'open-odoo';
            out.href = location.origin + where;
            out.target = '_blank';
            out.rel = 'noopener';
            out.textContent = t('open_record', 'Open in Odoo');
            box.appendChild(out);
        });
        return box.childNodes.length ? box : null;
    }

    /** The way into the record. The sentence already named it. */
    function openOdooLink(row) {
        const model = onlyText(row && row.model).trim();
        const id = Number(row && row.id);
        if (!model || !(id > 0)) return null;
        const where = '/web#id=' + id
            + '&model=' + encodeURIComponent(model)
            + '&view_type=form';
        const out = document.createElement('a');
        out.className = 'open-odoo';
        out.href = location.origin + where;
        out.target = '_blank';
        out.rel = 'noopener';
        out.textContent = t('open_record', 'Open in Odoo');
        return out;
    }

    /**
     * What the thread keeps of a script: the fields that were filled, the
     * one line, the link, and when. Spoken only the time it happens.
     */
    function traceTitle(trace) {
        const said = onlyText(trace && trace.title).trim();
        if (said) return said;
        const model = onlyText(trace && trace.record && trace.record.model).trim();
        const key = onlyText(trace && trace.record && trace.record.key).trim();
        const kind = (draftKinds || []).find(function (row) {
            return (key && row.key === key) || (model && row.model === model);
        });
        return kind ? onlyText(kind.label).trim() : '';
    }

    function paintTrace(trace, speakIt) {
        if (!els.log || !trace) return null;
        const text = onlyText(trace.text).trim();
        if (!text) return null;
        const li = document.createElement('li');
        li.className = 'assistant trace';
        const title = traceTitle(trace);
        if (title) {
            const head = document.createElement('h3');
            head.className = 'draft-head';
            head.textContent = title;
            li.appendChild(head);
        }
        const lines = Array.isArray(trace.lines) ? trace.lines : [];
        if (lines.length) {
            const list = document.createElement('ul');
            list.className = 'draft-fields';
            lines.forEach(function (line) {
                const label = onlyText(line && line.label).trim();
                const value = onlyText(line && line.value).trim();
                if (!label || !value) return;
                const row = document.createElement('li');
                row.className = 'draft-field is-done';
                const name = document.createElement('span');
                name.className = 'draft-name';
                name.textContent = label;
                const said = document.createElement('span');
                said.className = 'draft-value';
                said.textContent = value;
                row.appendChild(name);
                row.appendChild(said);
                list.appendChild(row);
            });
            if (list.childNodes.length) li.appendChild(list);
        }
        const head = document.createElement('p');
        head.className = 'trace-line';
        head.textContent = text;
        li.appendChild(head);
        const link = openOdooLink(trace.record);
        if (link) li.appendChild(link);
        armTraceEdit(li, trace.record);
        armTraceShare(li);
        const when = formatWhen(trace.timestamp);
        if (when) {
            const time = document.createElement('time');
            time.className = 'trace-when';
            time.dateTime = onlyText(trace.timestamp).trim();
            time.textContent = when;
            li.appendChild(time);
        }
        els.log.appendChild(li);
        stampCard(li);
        scrollThread();
        if (speakIt && text) {
            tellPocket(text);
            playCue('ready').then(function () { speak(text); });
        }
        return li;
    }

    function formatWhen(raw) {
        const text = onlyText(raw).trim();
        if (!text) return '';
        const iso = text.indexOf('T') === -1 ? text.replace(' ', 'T') + 'Z' : text;
        const date = new Date(iso);
        if (isNaN(date.getTime())) return text;
        try {
            return date.toLocaleString(document.documentElement.lang || undefined, {
                dateStyle: 'medium',
                timeStyle: 'short',
            });
        } catch (e) {
            return text;
        }
    }

    function askCancelMarked(state) {
        const cards = inboxChecked();
        const card = document.createElement('div');
        const h = document.createElement('h2');
        h.textContent = t('cancel_plans', 'Reject the marked plans?');
        card.appendChild(h);
        const p = document.createElement('p');
        p.textContent = t(
            'cancel_plans_body',
            'This can throw away several minutes of notes already turned into plans.',
        );
        card.appendChild(p);
        const row = document.createElement('div');
        row.className = 'row';
        const yes = document.createElement('button');
        yes.type = 'button';
        yes.className = 'yes';
        yes.textContent = t('yes_reject', 'Yes, reject');
        const no = document.createElement('button');
        no.type = 'button';
        no.className = 'no';
        no.textContent = t('keep_plans', 'Keep them');
        row.appendChild(no);
        row.appendChild(yes);
        card.appendChild(row);
        yes.addEventListener('click', function () {
            resolveMarked('cancel', state, cards);
        });
        no.addEventListener('click', function () {
            showInbox();
        });
        showFloat(card, 'cancel');
    }

    /**
     * One line of a write, without the traffic light or the nested dot.
     * The walkie does not show a danger level; the words are the decision.
     *
     * Alternation, not a class: ``[🟢🟡🔴]`` eats one UTF-16 half and the
     * leftover surrogate paints as a diamond on Android.
     */
    function planLineText(line) {
        let out = onlyText(line).trim();
        if (out.charAt(0) === '·') out = out.slice(1).trim();
        out = out.replace(/^(?:🟢|🟡|🔴|⚠)\uFE0F?\s*/, '');
        return out.replace(/⚠\uFE0F?/g, '').trim();
    }

    /**
     * The way into Odoo for a plan. There the person approves it with
     * their own session; here only an accredited phone accepts it.
     */
    function approvalLink(card) {
        const where = onlyText(card && card.odoo_url).trim();
        if (!where || card.script || where.charAt(0) !== '/') return null;
        const out = document.createElement('a');
        out.className = 'open-odoo';
        out.href = location.origin + where;
        out.target = '_blank';
        out.rel = 'noopener';
        out.textContent = t('approve_in_odoo', 'Approve in Odoo');
        return out;
    }

    function showInbox() {
        const box = document.createElement('div');
        box.className = 'inbox-box';
        const h = document.createElement('h2');
        h.textContent = t('pending_auth', 'Pending authorizations');
        box.appendChild(h);
        if (!pendingCards.length) {
            const empty = document.createElement('p');
            empty.className = 'inbox-empty';
            empty.textContent = t('pending_empty', 'No pending authorizations.');
            box.appendChild(empty);
            inboxOpen = true;
            showFloat(box, 'inbox');
            return;
        }
        const tools = document.createElement('div');
        tools.className = 'inbox-toolbar';
        [
            ['all', 'select_all', 'All'],
            ['none', 'select_none', 'None'],
            ['invert', 'invert', 'Invert'],
        ].forEach(function (spec) {
            const btn = document.createElement('button');
            btn.type = 'button';
            btn.textContent = t(spec[1], spec[2]);
            btn.addEventListener('click', function () { markInbox(spec[0]); });
            tools.appendChild(btn);
        });
        box.appendChild(tools);
        const list = document.createElement('ul');
        list.className = 'inbox-list';
        pendingCards.forEach(function (card) {
            const li = document.createElement('li');
            li.className = 'inbox-item';
            const boxIn = document.createElement('input');
            boxIn.type = 'checkbox';
            boxIn.checked = true;
            boxIn.setAttribute('data-vid', card.verification_id);
            li.appendChild(boxIn);
            const body = document.createElement('div');
            const title = onlyText(card.title).trim();
            if (title) {
                const name = document.createElement('h3');
                name.textContent = title;
                body.appendChild(name);
            }
            const steps = (card.plan || []).map(planLineText).filter(Boolean);
            if (steps.length) {
                const ul = document.createElement('ul');
                steps.forEach(function (line) {
                    const step = document.createElement('li');
                    step.textContent = line;
                    ul.appendChild(step);
                });
                body.appendChild(ul);
            }
            const open = approvalLink(card);
            if (open) {
                body.appendChild(open);
                body.classList.add('inbox-open');
                body.addEventListener('click', function (ev) {
                    if (ev.target === open) return;
                    open.click();
                });
            }
            li.appendChild(body);
            list.appendChild(li);
        });
        box.appendChild(list);
        const actions = document.createElement('div');
        actions.className = 'inbox-actions';
        const accept = document.createElement('button');
        accept.type = 'button';
        accept.className = 'yes';
        accept.textContent = t('accept', 'Accept');
        const cancel = document.createElement('button');
        cancel.type = 'button';
        cancel.className = 'no';
        cancel.textContent = t('cancel', 'Cancel');
        // Cancel on the left, accept under the thumb.
        actions.appendChild(cancel);
        actions.appendChild(accept);
        box.appendChild(actions);
        const state = document.createElement('p');
        state.className = 'state';
        box.appendChild(state);
        accept.addEventListener('click', function () {
            resolveMarked('accept', state);
        });
        cancel.addEventListener('click', function () {
            if (!inboxChecked().length) {
                state.textContent = t('no_selection', 'Mark at least one.');
                return;
            }
            askCancelMarked(state);
        });
        inboxOpen = true;
        showFloat(box, 'inbox');
        paintLocks();
    }

    async function loadPending() {
        if (!apiKey()) return;
        try {
            const data = await postJson('/secretary/verification/pending', {});
            if (!data || data.status !== 'ok') return;
            setPendingCards(data.items || []);
        } catch (e) { /* offline */ }
    }

    function paintSessionName(name) {
        if (arguments.length) sessionLabel = onlyText(name).trim();
        if (!els.sessionName) return;
        // The bar is as wide as a phone: the chip carries three letters and
        // which session you are in goes to the label, where a long press or a
        // screen reader finds it.
        els.sessionName.textContent = t('sessions_short', 'Ses');
        const full = sessionLabel || t('sessions', 'Sessions');
        if (els.session) {
            els.session.setAttribute('title', full);
            els.session.setAttribute('aria-label', full);
        }
    }

    function currentSessionId() {
        return localStorage.getItem(SID) || '';
    }

    async function listSessions() {
        if (!apiKey()) return [];
        try {
            const resp = await fetch(
                '/secretary/sessions',
                { headers: headers(), cache: 'no-store' },
            );
            const data = await resp.json();
            if (!resp.ok || data.status !== 'ok') return pocketList();
            rememberList(data.sessions || []);
            return data.sessions || [];
        } catch (e) {
            return pocketList();
        }
    }

    async function switchSession(id) {
        if (!id) return;
        localStorage.setItem(SID, String(id));
        dismissFloat();
        dropMarks();
        if (draft && draft.readonly) closeDraft(true);
        if (els.log) els.log.innerHTML = '';
        const ok = await loadSession();
        if (ok === true || ok === 'stale') return;
        if (ok === 'kept' && lastDoor.reason !== 'network') return;
        const pocket = readPocket();
        const thread = pocket.threads && pocket.threads[String(id)];
        if (!thread) sayOffline();
    }

    async function createSession() {
        if (scriptBlocked()) return;
        dismissFloat();
        // The live card is this user's, not the thread's. A new session
        // does not inherit it; alreadyGone so the close does not race
        // the create that drops the same row.
        if (draft) closeDraft(true);
        if (listDraft) closeList(true);
        try {
            const data = await postJson('/secretary/sessions/create', {});
            if (data && data.session_id) {
                localStorage.setItem(SID, String(data.session_id));
                dropMarks();
                if (els.log) els.log.innerHTML = '';
                await loadSession();
            }
        } catch (e) {
            sayOffline();
        }
    }

    function askDeleteSession(id, name) {
        const card = document.createElement('div');
        const h = document.createElement('h2');
        h.textContent = t('delete_session', 'Delete this session?');
        card.appendChild(h);
        const p = document.createElement('p');
        p.textContent = onlyText(name).trim() || t('sessions', 'Sessions');
        card.appendChild(p);
        const row = document.createElement('div');
        row.className = 'row';
        const yes = document.createElement('button');
        yes.type = 'button';
        yes.className = 'yes';
        yes.textContent = t('yes_delete', 'Yes, delete');
        const no = document.createElement('button');
        no.type = 'button';
        no.className = 'no';
        no.textContent = t('keep_session', 'Keep it');
        row.appendChild(no);
        row.appendChild(yes);
        card.appendChild(row);
        yes.addEventListener('click', function () {
            deleteSession(id);
        });
        no.addEventListener('click', function () {
            showSessions();
        });
        showFloat(card, 'cancel');
    }

    async function deleteSession(id) {
        dismissFloat();
        try {
            const data = await postJson('/secretary/sessions/delete', {
                session_id: id,
            });
            if (!data || data.status !== 'ok') return;
            if (String(id) === currentSessionId()) {
                const left = await listSessions();
                if (left.length) await switchSession(left[0].id);
                else await createSession();
                return;
            }
            showSessions();
        } catch (e) {
            sayOffline();
        }
    }

    async function showSessions() {
        const rows = await listSessions();
        const box = document.createElement('div');
        box.className = 'inbox-box';
        const h = document.createElement('h2');
        h.textContent = t('sessions', 'Sessions');
        box.appendChild(h);
        const make = document.createElement('button');
        make.type = 'button';
        make.className = 'yes';
        make.textContent = t('new_session', 'New session');
        make.addEventListener('click', createSession);
        box.appendChild(make);
        const list = document.createElement('ul');
        list.className = 'session-list';
        const current = currentSessionId();
        rows.forEach(function (row) {
            const li = document.createElement('li');
            li.className = 'session-item';
            if (String(row.id) === current) li.classList.add('is-on');
            const open = document.createElement('button');
            open.type = 'button';
            open.className = 'open';
            open.textContent = onlyText(row.name).trim() || ('#' + row.id);
            open.addEventListener('click', function () {
                switchSession(row.id);
            });
            const drop = document.createElement('button');
            drop.type = 'button';
            drop.className = 'drop';
            drop.setAttribute('aria-label', t('delete_session', 'Delete this session?'));
            drop.textContent = '×';
            drop.addEventListener('click', function (ev) {
                ev.stopPropagation();
                askDeleteSession(row.id, row.name);
            });
            li.appendChild(open);
            li.appendChild(drop);
            list.appendChild(li);
        });
        box.appendChild(list);
        // Under the list, where it is read after seeing what it is about
        // to take: months of threads are not emptied one × at a time.
        // Whenever there is anything to take, so it is always in the same
        // place: one that comes and goes is one nobody trusts is there.
        if (rows.length) {
            const all = document.createElement('button');
            all.type = 'button';
            all.className = 'session-wipe';
            all.textContent = t('delete_all_sessions', 'Delete all');
            all.addEventListener('click', function () {
                askDeleteAllSessions(rows.length);
            });
            box.appendChild(all);
        }
        showFloat(box, 'sessions');
    }

    function askDeleteAllSessions(count) {
        const card = document.createElement('div');
        const h = document.createElement('h2');
        h.textContent = t('delete_all_sessions', 'Delete all');
        card.appendChild(h);
        const p = document.createElement('p');
        // How many there are, so the number is what is being agreed to.
        p.textContent = t(
            'delete_all_ask', 'Delete every session? There are %s.',
        ).replace('%s', String(count));
        card.appendChild(p);
        const row = document.createElement('div');
        row.className = 'row';
        const no = document.createElement('button');
        no.type = 'button';
        no.className = 'no';
        no.textContent = t('cancel', 'Cancel');
        no.addEventListener('click', showSessions);
        const yes = document.createElement('button');
        yes.type = 'button';
        yes.className = 'yes';
        yes.textContent = t('yes_delete', 'Yes, delete');
        yes.addEventListener('click', deleteAllSessions);
        row.appendChild(no);
        row.appendChild(yes);
        card.appendChild(row);
        showFloat(card, 'cancel');
    }

    async function deleteAllSessions() {
        dismissFloat();
        try {
            const data = await postJson('/secretary/sessions/delete_all', {});
            if (!data || data.status !== 'ok') return;
        } catch (e) {
            sayOffline();
            return;  // offline: nothing was deleted either
        }
        // Every thread it could have been in is gone, this one included.
        try { localStorage.removeItem(SID); } catch (e) { /* ignore */ }
        if (draft) closeDraft(true);
        if (listDraft) closeList(true);
        dropMarks();
        if (els.log) els.log.innerHTML = '';
        await loadSession();
    }

    /**
     * Choosing here is the user saying "that one", not a new sentence. When
     * the row names a record, it gets marked and the request that raised the
     * card is asked again — now against the record. A row with no record
     * behind it can only be repeated as words.
     */
    function showPick(items, said) {
        const asked = onlyText(said).trim();
        const rows = [];
        (items || []).forEach(function (item) {
            const label = onlyText(item && item.label).trim();
            if (!label) return;
            const model = onlyText(item.model).trim();
            const id = Number(item.id);
            rows.push({
                label: label,
                id: item.id,
                ref: model && id > 0
                    ? { model: model, id: id, label: label }
                    : null,
            });
        });
        if (!rows.length) return;
        const box = document.createElement('div');
        box.className = 'inbox-box';
        const h = document.createElement('h2');
        h.textContent = t('pick_one', 'Choose one');
        box.appendChild(h);
        const list = document.createElement('ul');
        list.className = 'pick-list';
        rows.forEach(function (row) {
            const li = document.createElement('li');
            li.className = 'pick-item';
            const btn = document.createElement('button');
            btn.type = 'button';
            btn.textContent = row.label;
            btn.addEventListener('click', function () {
                dismissFloat();
                if (row.ref && asked) {
                    dropMarks();
                    marks.set(markKey(row.ref.model, row.ref.id), row.ref);
                    offerTurn(asked);
                    return;
                }
                offerTurn(row.label);
            });
            li.appendChild(btn);
            list.appendChild(li);
        });
        box.appendChild(list);
        showFloat(box, 'pick');
    }

    function setDrawer(open) {
        drawerOpen = !!open;
        if (els.drawer) {
            els.drawer.classList.toggle('is-open', drawerOpen);
            els.drawer.classList.remove('is-dragging');
            els.drawer.style.transform = '';
        }
        if (els.backdrop) {
            els.backdrop.classList.toggle('is-open', drawerOpen);
            els.backdrop.style.opacity = '';
        }
        if (!drawerOpen && els.apiKey) els.apiKey.blur();
    }

    function drawerWidth() {
        return els.drawer.offsetWidth || 280;
    }

    function onDrawerPointerDown(ev, mode) {
        if (mode === 'close' && ev.target.closest('input, button, textarea, a, label')) return;
        if (mode === 'open' && drawerOpen) return;
        drawerDrag = {
            mode: mode,
            x0: ev.clientX,
            width: drawerWidth(),
        };
        els.drawer.classList.add('is-dragging');
        if (els.drawer.setPointerCapture && ev.pointerId != null) {
            try { ev.currentTarget.setPointerCapture(ev.pointerId); } catch (e) { /* old webview */ }
        }
    }

    function onDrawerPointerMove(ev) {
        if (!drawerDrag) return;
        const w = drawerDrag.width;
        if (drawerDrag.mode === 'close') {
            const x = Math.min(0, ev.clientX - drawerDrag.x0);
            els.drawer.style.transform = 'translateX(' + x + 'px)';
            els.backdrop.style.opacity = String(Math.max(0, 1 + x / w));
        } else {
            const x = Math.max(-w, Math.min(0, ev.clientX - w));
            els.drawer.style.transform = 'translateX(' + x + 'px)';
            els.backdrop.classList.add('is-open');
            els.backdrop.style.opacity = String(Math.min(1, (ev.clientX) / w));
        }
    }

    function onDrawerPointerUp(ev) {
        if (!drawerDrag) return;
        const dx = ev.clientX - drawerDrag.x0;
        const mode = drawerDrag.mode;
        drawerDrag = null;
        els.drawer.classList.remove('is-dragging');
        if (mode === 'close') {
            if (dx < -48) cancelKey();
            else setDrawer(true);
        } else if (dx > 48) {
            openDrawer();
        } else {
            setDrawer(false);
        }
    }

    function openDrawer() {
        if (drawerOpen) return;
        paintLayout();
        paintSounds();
        paintCardCompact();
        paintIconPx();
        setDrawer(true);
        enterLayer('drawer');
    }

    function acceptDrawer() {
        if (!drawerOpen) return;
        commitLayout();
        commitSounds();
        commitCardCompact();
        commitIconPx();
        savePrefs();
        setDrawer(false);
        leaveLayerFromUi();
    }

    function cancelKey() {
        if (keyLayerOpen()) return;
        if (!drawerOpen) return;
        paintLayout();
        paintSounds();
        paintCardCompact();
        paintIconPx();
        setDrawer(false);
        if (!closingFromPop) leaveLayerFromUi();
    }

    function paintDoorBusy(busy) {
        doorBusy = !!busy;
        if (els.pinCard) {
            els.pinCard.classList.toggle('is-busy', doorBusy);
            if (doorBusy) els.pinCard.setAttribute('aria-busy', 'true');
            else els.pinCard.removeAttribute('aria-busy');
        }
        if (els.acceptKey) els.acceptKey.disabled = doorBusy;
        if (els.apiKey) {
            if (doorBusy) els.apiKey.setAttribute('readonly', '');
            else els.apiKey.removeAttribute('readonly');
        }
        if (els.cancelDoor) els.cancelDoor.disabled = false;
    }

    function setDoorStatus(text, spinning) {
        if (!els.keyStatus) return;
        els.keyStatus.textContent = '';
        if (spinning) {
            const spin = document.createElement('span');
            spin.className = 'draft-spin';
            spin.setAttribute('aria-hidden', 'true');
            els.keyStatus.appendChild(spin);
        }
        if (text) els.keyStatus.appendChild(document.createTextNode(text));
    }

    /**
     * The stored key never shows in the clear: the field is empty and its
     * hint is the last four characters. Typing replaces the key.
     */
    function paintKeyField() {
        if (!els.apiKey) return;
        els.apiKey.value = '';
        const key = apiKey();
        els.apiKey.setAttribute('placeholder', key
            ? '••••' + key.slice(-4)
            : t('key_placeholder', 'API key or PIN'));
    }

    function showKey() {
        if (!els.pinLayer) return;
        paintKeyField();
        if (!doorBusy) setDoorStatus('', false);
        if (keyLayerOpen()) return;
        els.pinLayer.hidden = false;
        enterLayer('key');
        if (els.apiKey && !doorBusy) {
            els.apiKey.removeAttribute('readonly');
            els.apiKey.focus();
        }
    }

    function hideKey() {
        const was = keyLayerOpen();
        if (els.pinLayer) els.pinLayer.hidden = true;
        if (els.apiKey) els.apiKey.blur();
        if (was && !closingFromPop) leaveLayerFromUi();
    }

    function cancelDoor() {
        doorWait += 1;
        if (doorBusy) {
            sessionLoadGen += 1;
            try {
                if (doorHeldKey) localStorage.setItem(KEY, doorHeldKey);
                else localStorage.removeItem(KEY);
            } catch (e) { /* ignore */ }
        }
        paintDoorBusy(false);
        paintKeyField();
        setDoorStatus('', false);
        hideKey();
    }

    async function acceptKey() {
        if (doorBusy) return;
        const value = els.apiKey ? els.apiKey.value.trim() : '';
        const previous = apiKey();
        if (!value && previous) {
            // Nothing typed over the hidden key: it stays as it was.
            setDoorStatus('', false);
            hideKey();
            return;
        }
        const pin = typedPin(value);
        const sent = pin || value;
        if (sent !== previous) forgetLocalPerson();
        try {
            localStorage.setItem(KEY, sent);
        } catch (e) {
            setDoorStatus(t('error', 'Error'), false);
            return;
        }
        if (!value) {
            keyLocked = false;
            paintWho({});
            setDoorStatus(t('cleared', 'Cleared.'), false);
            hideKey();
            paintGate();
            return;
        }
        const wait = (doorWait += 1);
        doorHeldKey = previous;
        setDoorStatus(t('confirming', 'Confirming…'), true);
        paintDoorBusy(true);
        let ok = false;
        try {
            ok = await loadSession();
        } finally {
            if (wait === doorWait) paintDoorBusy(false);
        }
        // A newer door, cancel, or forget won; that load paints. Do not roll back.
        if (ok === 'stale' || wait !== doorWait) return;
        if (!ok) {
            keyLocked = false;
            try {
                if (pin && previous) localStorage.setItem(KEY, previous);
                else if (lastDoor.reason === 'bad_key') localStorage.removeItem(KEY);
            } catch (e) { /* ignore */ }
            setDoorStatus(doorFailText(), false);
            paintGate();
            return;
        }
        keyLocked = true;
        setDoorStatus(t('saved', 'Saved on this device.'), false);
        hideKey();
        paintGate();
        loadPending();
        askAndroidPermissions();
        armPush();
    }

    function changeKey() {
        showKey();
    }

    function notesBridge() {
        try {
            return window.AndroidNotes || AndroidNotes || null;
        } catch (e) {
            return null;
        }
    }

    /** Shell only: opens the same native URL screen as first run. */
    function paintChangeUrl() {
        const btn = els.changeUrl;
        if (!btn) return;
        const bridge = notesBridge();
        let can = !!(bridge && typeof bridge.editBase === 'function');
        try {
            // An app built for one Odoo has no address to change.
            if (can && bridge.baseFixed && bridge.baseFixed()) can = false;
        } catch (e) { /* an older shell */ }
        btn.hidden = !can;
    }

    function changeUrl() {
        const bridge = notesBridge();
        if (!bridge || typeof bridge.editBase !== 'function') return;
        try {
            bridge.editBase();
        } catch (e) { /* not in the shell */ }
    }

    function onPopState() {
        if (navSkip) {
            navSkip -= 1;
            return;
        }
        const name = layers.pop();
        if (!name) {
            dropGone();
            paintBack();
            return;
        }
        // Back, but the thing stays: it only stepped down a level, or it
        // asks first.
        function stay() {
            layers.push(name);
            try { history.pushState({ secretary: name }, ''); } catch (e) { /* old */ }
        }
        closingFromPop = true;
        if (name === 'fab') {
            if (fabSel != null) {
                fabSel = null;
                layoutFab();
                dropFabJobsSoon();
                stay();
            } else {
                setFabOpen(false);
            }
        } else if (name === 'share') {
            closeShareMenu();
        } else if (name === 'card') {
            stay();
            closingFromPop = false;
            askCancelCard();
        } else if (name === 'key') {
            paintKeyField();
            if (els.keyStatus) els.keyStatus.textContent = '';
            hideKey();
        } else if (name === 'drawer') {
            paintSounds();
            setDrawer(false);
        } else if (name === 'picture') {
            if (window.pnsImageViewer) window.pnsImageViewer.close();
        } else if (name === 'batch-face') {
            if (faceZoomed()) {
                resetFaceZoom();
                layers.push('batch-face');
                try { history.pushState({ secretary: 'batch-face' }, ''); } catch (e) { /* old */ }
            } else {
                const tr = document.querySelector('tr.batch-line.is-spot');
                if (tr) {
                    const li = tr.closest('.batch-card');
                    if (li) foldBatchFace(li, tr);
                }
            }
        } else {
            hideFloat();
        }
        closingFromPop = false;
        dropGone();
        paintBack();
    }

    /** Entries left by layers that already went: one step, not a dead press each. */
    function dropGone() {
        let dead = 0;
        while (layers.length && layers[layers.length - 1] === GONE) {
            layers.pop();
            dead += 1;
        }
        if (!dead) return;
        navSkip += 1;
        try { history.go(-dead); } catch (e) { navSkip -= 1; }
    }

    /** The PWA's back button: the same step as the phone's. */
    function goBack() {
        if (canGoBack()) {
            if (layers.some(function (n) { return n !== GONE; })) {
                try { history.back(); } catch (e) { /* ignore */ }
            } else {
                consumeBack();
            }
        }
        paintBack();
    }

    /**
     * Hardware back when history is empty but an overlay is still up
     * (WebView sometimes drops the pushState). True = consumed.
     */
    function consumeBack() {
        if (window.pnsImageViewer && window.pnsImageViewer.isOpen()) {
            window.pnsImageViewer.close();
            return true;
        }
        const tr = document.querySelector('tr.batch-line.is-spot');
        if (tr) {
            const li = tr.closest('.batch-card');
            if (li) {
                if (faceZoomed()) {
                    resetFaceZoom();
                    return true;
                }
                foldBatchFace(li, tr);
                if (layers.length && layers[layers.length - 1] === 'batch-face') {
                    leaveLayerFromUi();
                }
                return true;
            }
        }
        if (layers.some(function (n) { return n !== GONE; })) {
            try { history.back(); } catch (e) { /* ignore */ }
            return true;
        }
        return false;
    }
    window.__secretaryBack = consumeBack;

    function speechLang() {
        if (branding.lang) return String(branding.lang).replace('_', '-');
        return navigator.language || 'en-US';
    }

    /**
     * One voice held close, in a room with people and machines. Mono at
     * 16 kHz is what the transcriber listens to anyway, so asking for it
     * sends less and loses nothing. These are wishes, not demands: a phone
     * that cannot do it records the way it can.
     */
    const MIC_WANTS = {
        channelCount: 1,
        sampleRate: 16000,
        noiseSuppression: true,
        autoGainControl: true,
        echoCancellation: true,
    };

    let micGrant = null;

    function grantMic() {
        if (micReady) return Promise.resolve(true);
        if (micGrant) return micGrant;
        if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
            return Promise.resolve(true);
        }
        micGrant = navigator.mediaDevices.getUserMedia({ audio: true }).then(function (stream) {
            stream.getTracks().forEach(function (tr) { tr.stop(); });
            micReady = true;
            return true;
        }).catch(function () {
            micGrant = null;
            return false;
        });
        return micGrant;
    }

    function askAndroidPermissions() {
        // WebAPK / standalone: Android shows the system dialogs.
        // The Chrome install tab only shows a website prompt — skip it.
        if (!isStandalone()) return;
        grantMic();
        subscribePush();
    }

    function bumpHear(level) {
        const next = Number(level);
        if (!(next > hearLevel)) return;
        hearLevel = next > 1 ? 1 : next;
    }

    function audioCtx() {
        try {
            const AC = window.AudioContext || window.webkitAudioContext;
            if (!AC) return null;
            if (!cueCtx) cueCtx = new AC();
            if (cueCtx.state === 'suspended' && cueCtx.resume) cueCtx.resume();
            return cueCtx;
        } catch (e) {
            return null;
        }
    }

    function u8ToB64(bytes) {
        const parts = [];
        for (let i = 0; i < bytes.length; i += 0x8000) {
            parts.push(String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000)));
        }
        return btoa(parts.join(''));
    }

    function pcmToWav(pcm, sr) {
        const n = pcm.length;
        const buf = new ArrayBuffer(44 + n * 2);
        const view = new DataView(buf);
        function four(at, text) {
            for (let i = 0; i < 4; i += 1) view.setUint8(at + i, text.charCodeAt(i));
        }
        four(0, 'RIFF');
        view.setUint32(4, 36 + n * 2, true);
        four(8, 'WAVE');
        four(12, 'fmt ');
        view.setUint32(16, 16, true);
        view.setUint16(20, 1, true);
        view.setUint16(22, 1, true);
        view.setUint32(24, sr, true);
        view.setUint32(28, sr * 2, true);
        view.setUint16(32, 2, true);
        view.setUint16(34, 16, true);
        four(36, 'data');
        view.setUint32(40, n * 2, true);
        for (let i = 0; i < n; i += 1) view.setInt16(44 + i * 2, pcm[i], true);
        return 'data:audio/wav;base64,' + u8ToB64(new Uint8Array(buf));
    }

    function tonePcm(freq, ms, vol, sr) {
        const n = Math.floor(sr * ms / 1000);
        const pcm = new Int16Array(n);
        const attack = Math.floor(sr * 0.02);
        const release = Math.floor(sr * 0.05);
        for (let i = 0; i < n; i += 1) {
            let env = 1;
            if (i < attack) env = i / attack;
            else if (i > n - release) env = (n - i) / release;
            pcm[i] = Math.round(Math.sin(2 * Math.PI * freq * i / sr) * vol * env * 32767);
        }
        return pcm;
    }

    function joinPcm(parts) {
        let n = 0;
        for (let i = 0; i < parts.length; i += 1) n += parts[i].length;
        const out = new Int16Array(n);
        let at = 0;
        for (let i = 0; i < parts.length; i += 1) {
            out.set(parts[i], at);
            at += parts[i].length;
        }
        return out;
    }

    const CUE_SR = 22050;
    const CUE_URI = {
        down: pcmToWav(tonePcm(720, 70, 0.26, CUE_SR), CUE_SR),
        up: pcmToWav(tonePcm(440, 80, 0.24, CUE_SR), CUE_SR),
        ready: pcmToWav(joinPcm([
            tonePcm(620, 60, 0.24, CUE_SR),
            new Int16Array(Math.floor(CUE_SR * 0.04)),
            tonePcm(780, 80, 0.26, CUE_SR),
        ]), CUE_SR),
    };

    function soundOn(kind) {
        if (kind === 'open') return false;
        return sounds[kind] !== false;
    }

    function paintSounds() {
        document.querySelectorAll('[data-sound]').forEach(function (el) {
            el.checked = soundOn(el.getAttribute('data-sound'));
        });
    }

    function commitSounds() {
        document.querySelectorAll('[data-sound]').forEach(function (el) {
            sounds[el.getAttribute('data-sound')] = !!el.checked;
        });
        mirrorNoteSound();
    }

    function paintLayout() {
        if (!els.fabLayout) return;
        els.fabLayout.value = fabLayout === 'fan' ? 'fan' : 'flat';
    }

    function commitLayout() {
        fabLayout = els.fabLayout && els.fabLayout.value === 'fan' ? 'fan' : 'flat';
        layoutFab();
    }

    function paintCardCompact() {
        const on = !!cardCompact;
        document.documentElement.classList.toggle('is-card-compact', on);
        document.body.classList.toggle('is-card-compact', on);
        if (els.cardCompact) els.cardCompact.checked = on;
        if (draft) paintDraft();
        if (listDraft) paintListFilter();
    }

    function commitCardCompact() {
        cardCompact = !!(els.cardCompact && els.cardCompact.checked);
        paintCardCompact();
    }

    function iconPxOf(value) {
        const number = parseInt(value, 10);
        if (!number) return ICON_PX_DEFAULT;
        if (number < ICON_PX_MIN) return ICON_PX_MIN;
        if (number > ICON_PX_MAX) return ICON_PX_MAX;
        return number;
    }

    function paintIconPx() {
        const size = iconPxOf(iconPx);
        iconPx = size;
        document.documentElement.style.setProperty('--act', size + 'px');
        if (els.iconPx) els.iconPx.value = String(size);
        if (els.iconPxValue) els.iconPxValue.textContent = String(size);
    }

    function previewIconPx() {
        const size = iconPxOf(els.iconPx && els.iconPx.value);
        document.documentElement.style.setProperty('--act', size + 'px');
        if (els.iconPxValue) els.iconPxValue.textContent = String(size);
    }

    function commitIconPx() {
        iconPx = iconPxOf(els.iconPx && els.iconPx.value);
        paintIconPx();
    }

    function applyTalkBeat() {
        const n = branding && branding.talk_beat_seconds;
        const parsed = parseFloat(n);
        const seconds = (isFinite(parsed) && parsed > 0) ? parsed : 0.75;
        document.documentElement.style.setProperty('--talk-beat', seconds + 's');
        document.querySelectorAll('.has-talk').forEach(function (card) {
            card.classList.remove('has-talk');
            void card.offsetWidth;
            card.classList.add('has-talk');
        });
    }

    function applyPrefs(data) {
        const card = data || {};
        fabLayout = card.fab_layout === 'fan' ? 'fan' : 'flat';
        cardCompact = card.card_compact !== false;
        if (card.icon_px != null) iconPx = iconPxOf(card.icon_px);
        const incoming = card.sounds || {};
        document.querySelectorAll('[data-sound]').forEach(function (el) {
            const kind = el.getAttribute('data-sound');
            if (!kind) return;
            sounds[kind] = incoming[kind] !== false;
        });
        mirrorNoteSound();
        paintLayout();
        paintSounds();
        paintCardCompact();
        paintIconPx();
        if (els.fab && els.fab.classList.contains('is-open')) layoutFab();
    }

    function savePrefs() {
        const card = {
            fab_layout: fabLayout,
            card_compact: cardCompact,
            icon_px: iconPx,
            sounds: {},
        };
        document.querySelectorAll('[data-sound]').forEach(function (el) {
            card.sounds[el.getAttribute('data-sound')] = !!el.checked;
        });
        postJson('/secretary/prefs', card).then(function (res) {
            if (res && res.status === 'ok') applyPrefs(res);
        }).catch(function () { /* keep what the drawer accepted */ });
    }

    function bindSounds() {
        paintLayout();
        paintSounds();
        // The Android shell lends the page its own bridge; that is also what
        // says who raises the background notice and can silence it.
        const inApp = !!window.AndroidTts;
        document.querySelectorAll('[data-app-only]').forEach(function (el) {
            el.hidden = !inApp;
        });
        document.querySelectorAll('[data-sound-play]').forEach(function (el) {
            on(el, 'click', function () {
                playCue(el.getAttribute('data-sound-play'), true);
            });
        });
        if (els.iconPx) on(els.iconPx, 'input', previewIconPx);
    }

    function cueUri(kind) {
        if (kind === 'note') {
            return branding.notification_sound
                || '/secretary/sounds/notification.mp3';
        }
        return CUE_URI[kind];
    }

    function noteCueUrl() {
        const uri = cueUri('note');
        if (!uri) return '';
        try {
            return new URL(uri, window.location.origin).href;
        } catch (e) {
            return uri;
        }
    }

    /** Same channel as the key dialog and the drawer switch: the shell reads it. */
    function handNoteToShell() {
        const url = noteCueUrl();
        try { localStorage.setItem(NOTE_SOUND_URL, url); } catch (e) { /* ignore */ }
        try {
            const bridge = window.AndroidNotes || AndroidNotes;
            bridge.setCue(url);
        } catch (e) { /* a browser, or a shell without the method */ }
    }

    function mirrorNoteSound() {
        try {
            localStorage.setItem(NOTE_SOUND, soundOn('note') ? '1' : '0');
        } catch (e) { /* ignore */ }
        handNoteToShell();
    }

    function appInFront() {
        // Native onResume/onPause is the truth the shade gate uses.
        // evaluateJavascript for __secretaryLooking can arrive late.
        try {
            const bridge = window.AndroidNotes || AndroidNotes;
            const native = bridge.inFront();
            if (native === '0') return false;
            if (native === '1') return true;
        } catch (e) { /* browser, or shell without inFront yet */ }
        // Browser / old APK: the wrapper still mirrors into this flag.
        if (window.__secretaryLooking === false) return false;
        if (document.hidden) return false;
        if (document.visibilityState === 'hidden') return false;
        return true;
    }

    /**
     * A result the user is not looking at. The WebView cannot post an
     * Android notification; the wrapper can. `playCue('note')` is only
     * the file. This is the shade: text, the app icon, and that file if
     * the drawer still has it on.
     *
     * Gate on `appInFront` (`__secretaryLooking`), not document.hidden:
     * the WebView often stays "visible" after onPause. In front, the
     * page cue is enough — no Android shade.
     */
    function tellPocket(text) {
        if (appInFront()) return;
        const said = onlyText(text).replace(/\s+/g, ' ').trim();
        if (!said) return;
        const brief = said.length > 160 ? said.slice(0, 157) + '…' : said;
        try {
            const bridge = window.AndroidNotes || AndroidNotes;
            // A @JavascriptInterface method is not a JS property: asking
            // whether tell exists is false, and the note never posts.
            bridge.tell(brief, soundOn('note') ? '1' : '0');
            return;
        } catch (e) { /* a browser, or a shell without tell yet */ }
        if (typeof Notification === 'undefined') return;
        if (Notification.permission !== 'granted') return;
        if (soundOn('note')) playCue('note');
        try {
            new Notification(branding.name || 'Secretary', {
                body: brief,
                silent: true,
            });
        } catch (err) { /* this surface cannot post */ }
    }

    let readyGen = 0;
    let readyPlayer = null;

    function talkHasWitness() {
        return !!(noteRec || draft || listDraft);
    }

    /** A newer result, or leaving the page, drops the one still waiting. */
    function dropReadyCue() {
        readyGen += 1;
        const player = readyPlayer;
        readyPlayer = null;
        if (!player) return;
        try {
            player.pause();
            player.src = '';
        } catch (e) { /* already gone */ }
    }

    /** `try` is the drawer button: it lets you hear a cue you keep off. */
    function playCue(kind, tryIt, keep) {
        // The speaker off means silence, not «no voice». It is the switch
        // reached for on the way into a meeting, and a beep coming out of
        // an app that was just muted is the very thing it was pressed to
        // stop —there is no reading a drawer for it in that moment.
        // The notification cue is the pocket notice: that switch does
        // not apply, the drawer's own "Notification sound" one does.
        // Own cues (ready / down / up) are only while looking. Away, the
        // notification sound is the one that rings; playing both was two
        // beeps and the wrong file.
        if (!tryIt && kind !== 'note' && !appInFront()) return Promise.resolve();
        if (!tryIt && kind !== 'note' && !speakOut()) return Promise.resolve();
        if (!tryIt && !soundOn(kind)) return Promise.resolve();
        if (kind !== 'ready' && kind !== 'down' && kind !== 'up'
                && kind !== 'note' && isSpeaking()) return Promise.resolve();
        if (kind === 'note' && !tryIt) {
            try {
                const bridge = window.AndroidNotes || AndroidNotes;
                bridge.playCue(noteCueUrl());
                return Promise.resolve();
            } catch (e) { /* a browser: the Audio path below */ }
        }
        const uri = cueUri(kind);
        if (!uri || !window.Audio) return Promise.resolve();
        const isReady = kind === 'ready' && !tryIt;
        if (isReady) dropReadyCue();
        const mine = readyGen;
        const born = nowMs();
        return new Promise(function (resolve) {
            try {
                const player = new Audio(uri);
                player.setAttribute('playsinline', 'true');
                player.volume = 0.7;
                if (isReady) readyPlayer = player;
                let done = false;
                const finish = function () {
                    if (done) return;
                    if (isReady && mine !== readyGen) return;
                    done = true;
                    if (readyPlayer === player) readyPlayer = null;
                    resolve();
                };
                player.addEventListener('ended', finish);
                player.addEventListener('error', finish);
                if (isReady) {
                    player.addEventListener('playing', function () {
                        if (mine !== readyGen) return;
                        // Held by the pocket notice. That one already rang.
                        // A beep that starts late, with no card on the mic,
                        // is the pile coming out after the moment.
                        if (!keep && nowMs() - born > 800 && !talkHasWitness()) {
                            dropReadyCue();
                        }
                    });
                }
                const go = player.play();
                if (go && go.then) {
                    go.then(function () {
                        if (isReady && mine !== readyGen) {
                            try { player.pause(); } catch (e) { /* replaced */ }
                        }
                    }, function () {
                        if (!isReady || mine === readyGen) finish();
                    });
                }
            } catch (e) {
                resolve();
            }
        });
    }

    let listenArm = null;

    function cancelListenArm() {
        if (listenArm) {
            listenArm.live = false;
            listenArm = null;
        }
    }

    function armListen() {
        cancelListenArm();
        // Nothing to wait for when nothing is going to sound: listening
        // starts on the press and not a promise later.
        if (!soundOn('down') || !speakOut()) {
            startListen();
            return;
        }
        const arm = { live: true };
        listenArm = arm;
        playCue('down').then(function () {
            if (!arm.live) return;
            listenArm = null;
            startListen();
        });
    }

    function recorderMime() {
        const types = [
            'audio/webm;codecs=opus',
            'audio/webm',
            'audio/mp4',
            'audio/ogg;codecs=opus',
        ];
        if (!window.MediaRecorder) return '';
        if (!MediaRecorder.isTypeSupported) return '';
        for (let i = 0; i < types.length; i += 1) {
            if (MediaRecorder.isTypeSupported(types[i])) return types[i];
        }
        return '';
    }

    function hookHear(stream) {
        const ctx = audioCtx();
        if (!ctx || !ctx.createMediaStreamSource || !ctx.createAnalyser) return;
        try {
            hearSource = ctx.createMediaStreamSource(stream);
            hearAnalyser = ctx.createAnalyser();
            hearAnalyser.fftSize = 256;
            hearBuf = new Uint8Array(hearAnalyser.fftSize);
            hearSource.connect(hearAnalyser);
        } catch (e) { /* old webview */ }
    }

    function dropHear() {
        if (hearSource) {
            try { hearSource.disconnect(); } catch (e) { /* already gone */ }
        }
        hearSource = null;
        hearAnalyser = null;
        hearBuf = null;
    }

    function dropMic() {
        dropHear();
        if (micStream) {
            micStream.getTracks().forEach(function (tr) { tr.stop(); });
            micStream = null;
        }
    }

    function sampleHear() {
        if (!hearAnalyser || !hearBuf) return;
        hearAnalyser.getByteTimeDomainData(hearBuf);
        let sum = 0;
        for (let i = 0; i < hearBuf.length; i += 1) {
            const v = (hearBuf[i] - 128) / 128;
            sum += v * v;
        }
        bumpHear(Math.min(1, Math.sqrt(sum / hearBuf.length) * 4));
    }

    function blobToB64(blob) {
        return new Promise(function (resolve, reject) {
            const reader = new FileReader();
            reader.onload = function () {
                const url = onlyText(reader.result);
                const comma = url.indexOf(',');
                resolve(comma === -1 ? '' : url.slice(comma + 1));
            };
            reader.onerror = function () { reject(reader.error); };
            reader.readAsDataURL(blob);
        });
    }

    async function ensureMic() {
        const ok = await grantMic();
        if (ok) {
            if (els.keyStatus) {
                els.keyStatus.textContent = t('mic_ready', 'Microphone is ready.');
            }
            return true;
        }
        addBubble('assistant', t('mic_denied', 'Microphone access is required.'));
        if (els.keyStatus) {
            els.keyStatus.textContent = t('mic_denied', 'Microphone access is required.');
        }
        return false;
    }

    function startWave() {
        if (!els.wave) return;
        if (els.hud) els.hud.hidden = false;
        if (!hearAnalyser) hearLevel = 0.4;
        if (waveTimer) return;
        const ctx = els.wave.getContext('2d');
        const w = els.wave.width;
        const h = els.wave.height;
        function tick() {
            sampleHear();
            hearLevel *= 0.88;
            hearPhase += 0.3 + hearLevel * 0.9;
            ctx.clearRect(0, 0, w, h);
            const amp = 2 + hearLevel * (h * 0.42);
            ctx.strokeStyle = hearLevel > 0.2 ? '#c4a35a' : '#6b6570';
            ctx.lineWidth = 2;
            ctx.beginPath();
            for (let x = 0; x < w; x += 3) {
                const y = h / 2 + Math.sin((x / 12) + hearPhase) * amp;
                if (x === 0) ctx.moveTo(x, y);
                else ctx.lineTo(x, y);
            }
            ctx.stroke();
            waveTimer = window.requestAnimationFrame(tick);
        }
        tick();
    }

    function stopWave() {
        if (waveTimer) {
            window.cancelAnimationFrame(waveTimer);
            waveTimer = null;
        }
        hearLevel = 0;
        if (els.wave) {
            const ctx = els.wave.getContext('2d');
            ctx.clearRect(0, 0, els.wave.width, els.wave.height);
        }
        syncVoiceHud();
    }

    function keepListening() {
        return !wantStop && holding;
    }

    function paintNoteHold(on) {
        if (!els.noteHold) return;
        if (on && noteRec) {
            els.noteHold.textContent = t(
                'batch_note_hold', 'Tap the microphone again to cancel.',
            );
            els.noteHold.hidden = false;
            return;
        }
        els.noteHold.textContent = '';
        els.noteHold.hidden = true;
    }

    function paintListenChrome(on) {
        const listening = t('listening', 'Listening…');
        const heard = onlyText(els.live && els.live.textContent);
        if (on) {
            if (!heard || heard === listening) showLive(listening);
            paintNoteHold(true);
            startWave();
            return;
        }
        if (heard === listening) showLive('');
        paintNoteHold(false);
        stopWave();
    }

    function abortRecord() {
        listenGen += 1;
        recognizing = false;
        turnOpen = false;
        if (recorder && recorder.state === 'recording') {
            try { recorder.stop(); } catch (e) { /* already ended */ }
        }
        recorder = null;
        recChunks = [];
        dropMic();
        paintTalk();
    }

    async function afterRecord(blob, gen) {
        if (gen !== listenGen) return;
        recognizing = false;
        recorder = null;
        turnOpen = false;
        paintTalk();
        if (noteRec) {
            const job = noteRec;
            const discard = noteDiscard;
            noteDiscard = false;
            disarmLineNote();
            if (!discard && blob && blob.size >= 256) finishLineNote(job, blob);
            return;
        }
        if (!blob || blob.size < 256) {
            showLive(t('no_speech_heard', 'No speech heard.'));
            return;
        }
        const wasTranscribing = transcribing;
        transcribing = true;
        markTurnOpen();
        showLiveWait(t('transcribing', 'Transcribing…'));
        // Said on the card too: while the script is open, the card is where
        // you are looking, and a still one reads as a dead one.
        if (draft) draftSays('transcribing', 'Transcribing…');
        else if (listDraft) draftSays('transcribing', 'Transcribing…');
        else paintTalk();
        try {
            const text = await transcribeBlob(blob);
            if (gen !== listenGen) return;
            showLive('');
            if (text && draft) {
                // The script is open: this is a value, not a question. The
                // mark stays on through the placing, which is the slow half
                // and the one you walk away during: dropped here, leaving
                // mid-sentence left nothing watching and nothing to hear.
                draftSay(text);
            } else if (text && listDraft) {
                draftSay(text);
            } else if (text) offerTurn(text);
            else {
                markTurnClosed();
                showLive(t('no_speech_heard', 'No speech heard.'));
            }
        } catch (err) {
            if (gen !== listenGen) return;
            if (!(err && err.answered)) {
                // Never reached the server: the app went to the back with
                // the recording still on its way up. Kept, and sent again
                // from the front, rather than asking for it a second time.
                heldAudio = blob;
                markTurnClosed();
                return;
            }
            markTurnClosed();
            showLive('');
            const why = onlyText(err && err.message) || t(
                'speech_error',
                'Speech error.',
            );
            // With the script open the card is where you are looking; a
            // bubble behind it reads as nothing having happened.
            if (draft) draftStopped(why);
            else if (listDraft) draftStopped(why);
            else addBubble('assistant', why);
        } finally {
            transcribing = wasTranscribing;
            paintTalk();
        }
    }

    /**
     * A recording that never made it up, sent again now there is a front
     * to send it from. Only ever the one, and only in this tab: audio
     * outlives nothing here, so a web view that was reclaimed took it.
     */
    function nudgeAudio() {
        if (!heldAudio || transcribing) return;
        const blob = heldAudio;
        heldAudio = null;
        listenGen += 1;
        afterRecord(blob, listenGen);
    }

    // Some speech models only take wav or mp3; the recorder gives webm.
    // 16 kHz mono is what they listen at, and it stays under the server cap.
    const STT_SR = 16000;
    const STT_WAV_MAX = 6 * 1024 * 1024;

    async function blobToWavB64(blob) {
        const Offline = window.OfflineAudioContext || window.webkitOfflineAudioContext;
        const ctx = audioCtx();
        if (!Offline || !ctx || !blob.arrayBuffer) return '';
        try {
            const heard = await ctx.decodeAudioData(await blob.arrayBuffer());
            const frames = Math.ceil(heard.duration * STT_SR);
            if (!frames || frames * 2 + 44 > STT_WAV_MAX) return '';
            const offline = new Offline(1, frames, STT_SR);
            const src = offline.createBufferSource();
            src.buffer = heard;
            src.connect(offline.destination);
            src.start(0);
            const mono = (await offline.startRendering()).getChannelData(0);
            const pcm = new Int16Array(mono.length);
            for (let i = 0; i < mono.length; i += 1) {
                const v = Math.max(-1, Math.min(1, mono[i]));
                pcm[i] = Math.round(v * 32767);
            }
            const url = pcmToWav(pcm, STT_SR);
            return url.slice(url.indexOf(',') + 1);
        } catch (e) {
            return '';
        }
    }

    async function transcribeBlob(blob, opts) {
        // A line note is not a reply to the thread: given the thread's last
        // lines as hints, the speech model writes them in as if heard.
        const alone = !!(opts && opts.alone);
        const wav = await blobToWavB64(blob);
        const b64 = wav || await blobToB64(blob);
        if (!b64) return '';
        const data = await postJson('/secretary/transcribe', {
            audio: b64,
            mime: wav ? 'audio/wav' : (recMime || blob.type || ''),
            lang: speechLang(),
            // What this thread was just talking about is the best guess at
            // what is about to be said, names included.
            session_id: alone ? null : (currentSessionId() || null),
            hints: alone ? [] : markedLabels(),
        });
        if (data && data.status === 'ok') return onlyText(data.text).trim();
        const err = new Error(errorText(data, null));
        // The server answered, and what it answered was no. Told apart
        // from never having reached it, which is not an answer and is
        // worth trying again with the same recording.
        err.answered = true;
        throw err;
    }

    async function startListen() {
        if (!isStandalone()) return;
        if (recognizing || transcribing) return;
        if (!window.MediaRecorder) {
            addBubble('assistant', t(
                'no_speech',
                'This browser cannot record audio.',
            ));
            turnOpen = false;
            return;
        }
        if (!(await ensureMic())) {
            holding = false;
            turnOpen = false;
            return;
        }
        if (!keepListening() || !turnOpen) return;
        if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
            addBubble('assistant', t(
                'no_speech',
                'This browser cannot record audio.',
            ));
            turnOpen = false;
            return;
        }
        const gen = (listenGen += 1);
        let stream;
        try {
            stream = await navigator.mediaDevices.getUserMedia({ audio: MIC_WANTS });
        } catch (e) {
            addBubble('assistant', t('mic_denied', 'Microphone access is required.'));
            turnOpen = false;
            return;
        }
        if (gen !== listenGen || !keepListening() || !turnOpen) {
            stream.getTracks().forEach(function (tr) { tr.stop(); });
            return;
        }
        micStream = stream;
        hookHear(stream);
        recChunks = [];
        recMime = recorderMime();
        try {
            recorder = recMime
                ? new MediaRecorder(stream, { mimeType: recMime })
                : new MediaRecorder(stream);
        } catch (e) {
            dropMic();
            addBubble('assistant', t('speech_error', 'Speech error.'));
            turnOpen = false;
            return;
        }
        recMime = recorder.mimeType || recMime || 'audio/webm';
        recorder.ondataavailable = function (ev) {
            if (ev.data && ev.data.size) recChunks.push(ev.data);
        };
        recorder.onstop = function () {
            const blob = new Blob(recChunks, { type: recMime });
            recChunks = [];
            dropMic();
            afterRecord(blob, gen);
        };
        recognizing = true;
        paintTalk();
        try {
            recorder.start(1000);
        } catch (e) {
            recognizing = false;
            recorder = null;
            dropMic();
            paintTalk();
            addBubble('assistant', t('speech_error', 'Speech error.'));
            turnOpen = false;
            listenGen += 1;
            showLive('');
        }
    }

    function beginPress() {
        turnOpen = true;
        wantStop = false;
    }

    function stopListen() {
        cancelListenArm();
        holding = false;
        wantStop = true;
        if (recognizing && recorder && recorder.state === 'recording') {
            try { recorder.stop(); return; } catch (e) { /* fall through */ }
        }
        if (recognizing) {
            abortRecord();
            showLive(t('no_speech_heard', 'No speech heard.'));
        }
    }

    /**
     * The floating button, in two levels and two layouts.
     *
     * Every kind of record is a word: «Aviso», «Oportunidad». Tap one and
     * the others go, which is what makes room for its own three. Tap it
     * again and they come back — the same gesture as the round one, one
     * level down.
     *
     * Fan or plain list is a setting, and it changes where the words sit
     * and nothing else. Two structures would have been two sets of bugs.
     */
    /**
     * Script kinds first, in the order the server sent (kind sequence),
     * then the ones this app paints itself.
     *
     * A programmed menu with ``before`` asks to lead. The list and the
     * fan both read this order from the top: on the fan that is
     * counter-clockwise, aviso then oportunidad then Tickets then Tools.
     */
    function fabOutward() {
        const scripted = draftKinds.slice();
        const lead = [];
        const tail = [];
        const offered = captureKinds.filter(function (card) { return card.offered !== false; });
        offered.map(captureFabKind).concat([toolsKind()]).forEach(function (kind) {
            if (!kind) return;
            if (kind.before) lead.push(kind);
            else tail.push(kind);
        });
        return lead.concat(scripted).concat(tail);
    }

    function paintFab() {
        if (!els.fab) return;
        const kinds = fabOutward();
        const menu = document.getElementById('fab-menu');
        fabSel = null;
        cancelFabJobDrop();
        fabJobsFresh = false;
        fabJobPivot = null;
        clearFabItems(fabKindEls);
        clearFabItems(fabJobEls);
        fabKindEls = [];
        fabJobEls = [];
        fabShown = kinds.filter(function (kind) {
            return fabJobs(kind).length;
        });
        if (menu) {
            fabShown.forEach(function (kind, index) {
                const head = document.createElement('button');
                head.type = 'button';
                head.className = 'fab-item fab-kind';
                head.textContent = kind.label;
                head.setAttribute('aria-expanded', 'false');
                on(head, 'click', function (ev) {
                    ev.stopPropagation();
                    if (cardWaiting()) return;
                    if (kind.capture) {
                        setFabOpen(false);
                        scanCapture(kind.capture.code);
                        return;
                    }
                    const next = fabSel === index ? null : index;
                    if (next == null) {
                        fabSel = null;
                        layoutFab();
                        dropFabJobsSoon();
                        return;
                    }
                    cancelFabJobDrop();
                    fabSel = next;
                    fillFabJobs();
                    layoutFab();
                });
                menu.appendChild(head);
                fabKindEls.push(head);
            });
            watchFabLayout();
        }
        nameFab(kinds);
        els.fab.hidden = false;
        layoutFab();
    }

    /**
     * The button says what is behind it, in the words the server used.
     * «Avisos y oportunidades» written out here goes stale the day a third
     * kind shows up, and nothing on screen would say so.
     */
    function nameFab(kinds) {
        const button = document.getElementById('btn-fab');
        if (!button) return;
        const names = kinds.map(function (kind) { return kind.label; });
        if (!names.length) return;  // hidden anyway: nothing to name
        button.setAttribute('aria-label', names.join(', '));
        button.setAttribute('title', names.join(', '));
    }

    /**
     * What can be done to one kind of record, in the order it is offered.
     *
     * Read off what the server said this user can do, which it worked out
     * from the scripts that kind really has. A kind with no script for
     * changing simply has two.
     */
    function captureFabKind(card) {
        return {
            key: 'capture:' + card.code,
            label: card.label,
            capture: card,
            programmed: true,
            make: false,
        };
    }

    /** The card of this kind. A kind no longer installed paints bare, as the server does. */
    function captureCard(code) {
        return captureKinds.filter(function (card) {
            return card.code === code;
        })[0] || { code: code || '', label: code || '', columns: [] };
    }

    function toolsKind() {
        return {
            key: 'tools',
            label: t('fab_tools', 'Tools'),
            tools: true,
            programmed: true,
            make: false,
        };
    }

    function fabJobs(kind) {
        if (kind.capture) {
            return [{
                word: kind.label, icon: CAMERA_ICON,
                go: function () { scanCapture(kind.capture.code); },
            }];
        }
        if (kind.tools) {
            const tools = [{
                word: t('fab_where', 'Map'), icon: PIN_ICON,
                go: openHere,
            }];
            if (hasCalendar) {
                tools.push({
                    word: t('fab_cal', 'Calendar'), icon: CAL_ICON,
                    go: openCalendar,
                });
            }
            return tools;
        }
        const jobs = [];
        if (kind.make !== false) {
            jobs.push({
                word: t('fab_make', 'Create'), icon: PLUS_ICON,
                go: function () { openDraft(kind.key); },
            });
        }
        if (kind.list) {
            jobs.push({
                word: t('fab_list', 'List'), icon: LIST_ICON,
                go: function () { openList(kind); },
            });
        }
        return jobs;
    }

    /**
     * Camera or gallery. A browser on Android answers a file input with
     * the system photo picker, and that one has no camera: the camera only
     * opens when the input asks for it. The shell and the iPhone already
     * offer both on their own sheet.
     */
    function askPhoto(input) {
        if (shellApp() || !/Android/i.test(navigator.userAgent || '')) {
            input.click();
            return;
        }
        const card = document.createElement('div');
        const h = document.createElement('h2');
        h.textContent = t('photo_from', 'Add a photo');
        card.appendChild(h);
        const list = document.createElement('div');
        list.className = 'row-choices';
        [
            ['photo_camera', 'Camera', true],
            ['photo_gallery', 'Gallery', false],
        ].forEach(function (way) {
            const btn = document.createElement('button');
            btn.type = 'button';
            btn.textContent = t(way[0], way[1]);
            btn.addEventListener('click', function () {
                if (way[2]) input.setAttribute('capture', 'environment');
                else input.removeAttribute('capture');
                // Inside the tap: the browser opens nothing after it.
                input.click();
                dismissFloat();
            });
            list.appendChild(btn);
        });
        card.appendChild(list);
        const row = document.createElement('div');
        row.className = 'row';
        const no = document.createElement('button');
        no.type = 'button';
        no.className = 'no';
        no.textContent = t('cancel', 'Cancel');
        no.addEventListener('click', dismissFloat);
        row.appendChild(no);
        card.appendChild(row);
        showFloat(card, 'photo');
    }

    function scanInput() {
        let input = document.getElementById('ticket-scan');
        if (input) return input;
        input = document.createElement('input');
        input.id = 'ticket-scan';
        input.type = 'file';
        input.accept = 'image/*';
        input.multiple = true;
        input.setAttribute('multiple', 'multiple');
        // Off the page and out of the hit test. A half-hidden file input
        // still takes taps in the bar, between the menu and AI.
        input.style.position = 'fixed';
        input.style.left = '0';
        input.style.top = '0';
        input.style.width = '1px';
        input.style.height = '1px';
        input.style.opacity = '0';
        input.style.pointerEvents = 'none';
        document.body.appendChild(input);
        on(input, 'change', function () {
            const files = input.files ? Array.prototype.slice.call(input.files) : [];
            input.value = '';
            if (!files.length) return;
            const pile = scanPile;
            const kind = scanKind;
            scanPile = '';
            scanKind = '';
            if (pile) addBatchPhotos(pile, files);
            else startBatch(files, kind);
        });
        return input;
    }

    /** A new card of this kind. */
    function scanCapture(code) {
        scanKind = code || '';
        // «Add photos» given up halfway must not take this one.
        scanPile = '';
        askPhoto(scanInput());
    }

    function reshootInput() {
        let input = document.getElementById('ticket-reshoot');
        if (input) return input;
        input = document.createElement('input');
        input.id = 'ticket-reshoot';
        input.type = 'file';
        input.accept = 'image/*';
        input.style.position = 'fixed';
        input.style.left = '0';
        input.style.top = '0';
        input.style.width = '1px';
        input.style.height = '1px';
        input.style.opacity = '0';
        input.style.pointerEvents = 'none';
        document.body.appendChild(input);
        on(input, 'change', async function () {
            const file = input.files && input.files[0];
            const job = reshootJob;
            reshootJob = null;
            input.value = '';
            if (!file || !job) return;
            const shot = await Promise.all([shrinkPhoto(file), placeNow()]);
            const url = shot[0];
            const place = shot[1];
            if (!url) return;
            try {
                const data = await postJson('/secretary/batch/reshoot', {
                    batch_id: job.li.dataset.batch,
                    line_id: job.tr.dataset.line,
                    image: url,
                    lat: place && place.lat,
                    lng: place && place.lng,
                });
                if (data && data.error === 'posted') {
                    postedNote(job.li);
                    return;
                }
                if (!(place && place.lat != null)) {
                    pinWhenKnown(job.li.dataset.batch, job.tr.dataset.line);
                }
                if (!data || data.status !== 'ok') return;
                const fresh = (data.lines || []).filter(function (row) {
                    return String(row.id) === String(job.tr.dataset.line);
                })[0];
                if (fresh) keepScreen(url, fresh);
                markPileDirty(job.li);
                const img = job.tr.querySelector('img');
                if (img) {
                    img.dataset.v = String(Date.now());
                    img.removeAttribute('src');
                }
                delete job.tr.dataset.ready;
                armPileRead(job.li);
                applyBatch(job.li, data);
                spotRow(job.tr);
                captureCue();
                if (job.li.dataset.reading === '1') watchBatch(job.li.dataset.batch);
            } catch (e) { /* the old photo stays */ }
        });
        return input;
    }

    let reshootJob = null;

    function reshootTicket(li, tr) {
        reshootJob = { li: li, tr: tr };
        askPhoto(reshootInput());
    }

    const batchWatch = {};
    const batchPullGen = {};
    let scanPile = '';
    let scanKind = '';
    let noteRec = null;
    let noteDiscard = false;

    function resetLineMics() {
        document.querySelectorAll('.batch-mic.is-on').forEach(function (btn) {
            btn.classList.remove('is-on');
        });
    }

    function batchCell(key, text) {
        const td = document.createElement('td');
        td.className = 'batch-' + key;
        td.textContent = text || '';
        return td;
    }

    function batchBody(table) {
        let body = table.querySelector('tbody');
        if (body) return body;
        body = document.createElement('tbody');
        table.appendChild(body);
        return body;
    }

    function batchAct(role, icon, labelKey, label, go) {
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'batch-act batch-act-' + role;
        btn.setAttribute('aria-label', t(labelKey, label));
        btn.innerHTML = icon;
        on(btn, 'click', function (ev) {
            ev.preventDefault();
            ev.stopPropagation();
            if (btn.disabled) return;
            go();
        });
        return btn;
    }

    function rowBilled(tr) {
        const account = tr && tr.dataset.account;
        return account === 'draft' || account === 'posted';
    }

    function rowLocked(tr) {
        // A bill, draft or posted. The card stops. No bill: the phone
        // still sends.
        return rowBilled(tr);
    }

    /** What the card of this pile says. Empty when its kind does not say it. */
    function cardSays(li, path) {
        let at = captureCard(li && li.dataset.capture);
        path.split('.').forEach(function (key) { at = at && at[key]; });
        return typeof at === 'string' ? at : '';
    }

    function postedNote(li) {
        const said = cardSays(li, 'locked');
        if (said) askNoted(said);
    }

    function batchRow(card) {
        const tr = document.createElement('tr');
        tr.className = 'batch-line';
        const grip = document.createElement('td');
        grip.className = 'batch-grip';
        const handle = document.createElement('button');
        handle.type = 'button';
        handle.className = 'batch-drag';
        handle.hidden = true;
        handle.setAttribute('aria-label', (card && card.link && card.link.drag) || '');
        handle.innerHTML = GRIP_ICON;
        grip.appendChild(handle);
        const billLock = document.createElement('span');
        billLock.className = 'batch-bill-lock';
        billLock.setAttribute('aria-hidden', 'true');
        billLock.innerHTML = LOCK_ICON;
        grip.appendChild(billLock);
        tr.appendChild(grip);
        armLinkDrag(handle, tr);
        const pick = document.createElement('td');
        pick.className = 'batch-pick';
        const box = document.createElement('input');
        box.type = 'checkbox';
        box.disabled = true;
        on(box, 'click', function (ev) {
            ev.stopPropagation();
            const li = tr.closest('.batch-card');
            if (li) paintOdooMark(li);
        });
        on(pick, 'click', function (ev) {
            ev.stopPropagation();
        });
        pick.appendChild(box);
        tr.appendChild(pick);
        const shot = document.createElement('td');
        shot.className = 'batch-photo';
        const frame = document.createElement('span');
        frame.className = 'batch-shot';
        const img = document.createElement('img');
        img.alt = '';
        img.className = 'batch-thumb';
        on(img, 'click', function (ev) {
            ev.preventDefault();
            ev.stopPropagation();
            const li = tr.closest('.batch-card');
            if (li) showBatchFace(li, tr);
        });
        frame.appendChild(img);
        shot.appendChild(frame);
        tr.appendChild(shot);
        // One cell each, same size as the bar icons. Away from the thumb so a
        // tap does not start a pinch-zoom on the photo.
        const camCell = document.createElement('td');
        camCell.className = 'batch-tool';
        const cam = document.createElement('button');
        cam.type = 'button';
        cam.className = 'batch-reshoot';
        cam.setAttribute('aria-label', t('batch_reshoot', 'Take a new photo'));
        cam.innerHTML = CAMERA_ICON;
        on(cam, 'click', function (ev) {
            ev.preventDefault();
            ev.stopPropagation();
            const li = tr.closest('.batch-card');
            if (!li || !tr.dataset.line) return;
            if (rowLocked(tr)) {
                postedNote(li);
                return;
            }
            spotRow(tr);
            reshootTicket(li, tr);
        });
        camCell.appendChild(cam);
        tr.appendChild(camCell);
        const micCell = document.createElement('td');
        micCell.className = 'batch-tool';
        const mic = document.createElement('button');
        mic.type = 'button';
        mic.className = 'batch-mic';
        mic.disabled = true;
        mic.setAttribute('aria-label', t('batch_note', 'Voice note'));
        mic.innerHTML = MIC_ICON;
        on(mic, 'click', function (ev) {
            ev.preventDefault();
            ev.stopPropagation();
            if (rowLocked(tr)) {
                postedNote(tr.closest('.batch-card'));
                return;
            }
            if (mic.disabled) return;
            const li = tr.closest('.batch-card');
            if (li) toggleLineNote(li, tr);
        });
        micCell.appendChild(mic);
        tr.appendChild(micCell);
        const kind = batchCell('kind', t('batch_reading', 'Reading…'));
        armNoteClear(kind, tr);
        tr.appendChild(kind);
        const columns = (card && card.columns) || [];
        columns.forEach(function (col) {
            if (col.key === 'place') {
                const spot = batchCell('place', '');
                armNoteClear(spot, tr);
                tr.appendChild(spot);
                return;
            }
            const cell = batchCell('cap-' + col.key, '');
            cell.dataset.key = col.key;
            armNoteClear(cell, tr);
            tr.appendChild(cell);
        });
        if (!columns.some(function (col) { return col.key === 'place'; })) {
            const place = batchCell('place', '');
            armNoteClear(place, tr);
            tr.appendChild(place);
        }
        const note = batchCell('nota', '');
        armNoteClear(note, tr);
        tr.appendChild(note);
        return tr;
    }

    /** The cells as the server wrote them. A choice blinks. */
    function paintCaptureCells(tr, line) {
        const cells = line.cells || {};
        const ask = line.ask || {};
        tr.querySelectorAll('td[data-key]').forEach(function (cell) {
            const key = cell.dataset.key;
            const text = cells[key];
            cell.textContent = text == null ? '' : String(text);
            const choices = ask[key];
            const asking = !!(choices && choices.length) && !rowLocked(tr);
            cell.classList.toggle('is-ask', asking);
            cell._ask = asking ? choices : null;
        });
    }

    /** The few names the reading could be. One tap picks; elsewhere closes. */
    function openAsk(cell, tr) {
        closeAsk();
        const choices = cell._ask || [];
        const li = tr.closest('.batch-card');
        if (!choices.length || !li) return;
        const menu = document.createElement('div');
        menu.className = 'batch-ask-menu';
        choices.forEach(function (choice) {
            const btn = document.createElement('button');
            btn.type = 'button';
            btn.textContent = choice.label;
            on(btn, 'click', function (ev) {
                ev.preventDefault();
                ev.stopPropagation();
                closeAsk();
                postJson('/secretary/batch/choose', {
                    batch_id: li.dataset.batch,
                    line_id: tr.dataset.line,
                    key: cell.dataset.key,
                    value: choice.value,
                }).then(function (data) {
                    if (data && data.status === 'ok') {
                        markPileDirty(li);
                        applyBatch(li, data);
                    }
                }).catch(function () { /* the cell keeps blinking */ });
            });
            menu.appendChild(btn);
        });
        cell.appendChild(menu);
        cell.classList.add('is-asking');
        document.addEventListener('click', closeAsk, { once: true });
    }

    function closeAsk() {
        document.querySelectorAll('.batch-ask-menu').forEach(function (menu) {
            if (menu.parentNode) {
                menu.parentNode.classList.remove('is-asking');
                menu.parentNode.removeChild(menu);
            }
        });
    }

    /** The opened row: the face its kind sent, or else its columns. */
    function paintRowFace(face, li, tr) {
        let blocks = [];
        try { blocks = JSON.parse(tr.dataset.face || '[]'); } catch (e) { blocks = []; }
        if (!Array.isArray(blocks) || !blocks.length) {
            paintCaptureFace(face, li, tr);
            return;
        }
        const box = document.createElement('div');
        box.className = 'face-fields';
        paintFaceBlocks(box, blocks, tr.dataset.place || '');
        if (box.childNodes.length) face.appendChild(box);
    }

    /** Every column with something in it. */
    function paintCaptureFace(face, li, tr) {
        const card = captureCard(li.dataset.capture);
        const list = document.createElement('dl');
        list.className = 'batch-cap-face';
        ((card && card.columns) || []).forEach(function (col) {
            const spot = col.key === 'place' ? placeLink(tr.dataset.place || '') : null;
            const cell = tr.querySelector('td[data-key="' + col.key + '"]');
            const text = cell ? onlyText(cell.textContent) : '';
            if (!spot && !text.trim()) return;
            const dt = document.createElement('dt');
            dt.textContent = col.key === 'place' ? t('place', 'Location') : col.label;
            const dd = document.createElement('dd');
            if (spot) dd.appendChild(spot);
            else dd.textContent = text;
            list.appendChild(dt);
            list.appendChild(dd);
        });
        face.appendChild(list);
    }

    /**
     * The screen copy of a ticket pile. IndexedDB, not the service-worker
     * cache: an app update deletes that cache and must not delete the photos.
     * Odoo keeps the large photo. The phone keeps this one.
     */
    const SCREEN_SIDE = 1280;

    let cardDbPromise = null;
    let cardChain = Promise.resolve();

    function cardDb() {
        if (cardDbPromise) return cardDbPromise;
        cardDbPromise = new Promise(function (resolve, reject) {
            if (!window.indexedDB) {
                reject(new Error('no-idb'));
                return;
            }
            const open = window.indexedDB.open('secretary_cards', 1);
            open.onupgradeneeded = function () {
                const db = open.result;
                if (!db.objectStoreNames.contains('lines')) {
                    db.createObjectStore('lines', { keyPath: 'id' });
                }
                if (!db.objectStoreNames.contains('piles')) {
                    db.createObjectStore('piles', { keyPath: 'id' });
                }
            };
            open.onsuccess = function () { resolve(open.result); };
            open.onerror = function () { reject(open.error); };
        });
        return cardDbPromise;
    }

    function cardStore(name, mode, run) {
        const job = cardChain.then(function () {
            return cardDb();
        }).then(function (db) {
            return new Promise(function (resolve, reject) {
                const tx = db.transaction(name, mode);
                const store = tx.objectStore(name);
                let result;
                run(store, function (value) { result = value; });
                tx.oncomplete = function () { resolve(result); };
                tx.onerror = function () { reject(tx.error); };
            });
        }).catch(function () { return null; });
        cardChain = job.then(function () { return null; }, function () { return null; });
        return job;
    }

    function loadLine(id) {
        if (id == null || id === '') return Promise.resolve(null);
        return cardStore('lines', 'readonly', function (store, done) {
            const get = store.get(String(id));
            get.onsuccess = function () { done(get.result || null); };
        });
    }

    function saveLine(row) {
        if (!row || row.id == null) return Promise.resolve(null);
        row.id = String(row.id);
        return cardStore('lines', 'readwrite', function (store) {
            store.put(row);
        });
    }

    function forgetLine(id) {
        if (id == null || id === '') return Promise.resolve(null);
        return cardStore('lines', 'readwrite', function (store) {
            store.delete(String(id));
        });
    }

    function loadPile(id) {
        if (!id) return Promise.resolve(null);
        return cardStore('piles', 'readonly', function (store, done) {
            const get = store.get(String(id));
            get.onsuccess = function () { done(get.result || null); };
        });
    }

    function savePile(row) {
        if (!row || row.id == null) return Promise.resolve(null);
        row.id = String(row.id);
        return cardStore('piles', 'readwrite', function (store) {
            store.put(row);
        });
    }

    /** The checksum Odoo puts on the photo address. Not the local turn mark. */
    function serverStamp(url) {
        const query = String(url || '').split('?')[1] || '';
        const parts = query.split('&');
        let i;
        for (i = 0; i < parts.length; i += 1) {
            const bit = parts[i].split('=');
            if (bit[0] === 'v' && /^[0-9a-fA-F]{8}$/.test(bit[1] || '')) return bit[1];
        }
        return '';
    }

    function lineForDisk(line) {
        const copy = {};
        Object.keys(line || {}).forEach(function (key) {
            if (key !== 'thumb') copy[key] = line[key];
        });
        return copy;
    }

    /** Fields, note and payment link. The photo is filled in separately. */
    function rememberLine(line, batchId) {
        const id = line && line.id != null ? String(line.id) : '';
        if (!id) return Promise.resolve(null);
        return loadLine(id).then(function (prev) {
            const row = prev || { id: id };
            row.line = lineForDisk(line);
            if (batchId) row.batchId = String(batchId);
            const stamp = serverStamp(line.thumb);
            if (stamp) row.serverStamp = stamp;
            return saveLine(row);
        });
    }

    function rememberScreen(line, jpeg) {
        const id = line && line.id != null ? String(line.id) : '';
        if (!id || !jpeg) return Promise.resolve(null);
        return loadLine(id).then(function (prev) {
            const row = prev || { id: id };
            row.line = lineForDisk(line);
            row.jpeg = jpeg;
            row.serverStamp = serverStamp(line.thumb) || row.serverStamp || '';
            return saveLine(row);
        });
    }

    function rememberPile(li) {
        if (!li || !li.dataset.batch) return Promise.resolve(null);
        const dirty = li.dataset.sentDirty === '1';
        const sig = dirty ? '' : (li.dataset.sentSig || '');
        if (!sig && !dirty) return Promise.resolve(null);
        return savePile({ id: String(li.dataset.batch), sentSig: sig });
    }

    /** The large photo becomes the screen copy. Never stored at full size. */
    function screenPhoto(src) {
        return new Promise(function (resolve) {
            if (!src) {
                resolve('');
                return;
            }
            const img = new Image();
            img.onload = function () {
                let w = img.naturalWidth || img.width;
                let h = img.naturalHeight || img.height;
                if (!w || !h) {
                    resolve('');
                    return;
                }
                const scale = Math.min(1, SCREEN_SIDE / Math.max(w, h));
                w = Math.max(1, Math.round(w * scale));
                h = Math.max(1, Math.round(h * scale));
                const canvas = document.createElement('canvas');
                canvas.width = w;
                canvas.height = h;
                const pen = canvas.getContext('2d');
                if (!pen) {
                    resolve('');
                    return;
                }
                pen.drawImage(img, 0, 0, w, h);
                try {
                    resolve(canvas.toDataURL('image/jpeg', 0.8));
                } catch (e) {
                    resolve('');
                }
            };
            img.onerror = function () { resolve(''); };
            img.src = src;
        });
    }

    function keepScreen(src, line) {
        if (!src || !line || line.id == null) return;
        screenPhoto(src).then(function (baja) {
            if (baja) rememberScreen(line, baja);
        });
    }

    function showThumb(img, src) {
        if (!img || !src || img.getAttribute('src') === src) return;
        img.dataset.broken = '';
        img.src = src;
    }

    /**
     * Paint the screen copy. Download the large photo only when this phone
     * has none, or Odoo has a different one. That download is sync: it does
     * not mark the card as waiting to be sent.
     */
    function wantThumb(tr, url) {
        const img = tr && tr.querySelector('img');
        if (!img || !url) return;
        if (img.dataset.want === url && img.dataset.broken !== '1') return;
        img.dataset.want = url;
        const stamp = serverStamp(url);
        const lineId = tr.dataset.line;
        loadLine(lineId).then(function (row) {
            if (!img.isConnected || img.dataset.want !== url) return;
            const have = row && row.jpeg;
            const same = !!(have && stamp && row.serverStamp === stamp);
            const offline = typeof navigator !== 'undefined' && navigator.onLine === false;
            if (same || (have && (offline || !stamp))) {
                showThumb(img, row.jpeg);
                return;
            }
            if (offline) {
                if (have) showThumb(img, row.jpeg);
                else img.dataset.broken = '1';
                return;
            }
            const probe = new Image();
            probe.onload = function () {
                if (!img.isConnected || img.dataset.want !== url) return;
                const baja = (function () {
                    let w = probe.naturalWidth || probe.width;
                    let h = probe.naturalHeight || probe.height;
                    if (!w || !h) return '';
                    const scale = Math.min(1, SCREEN_SIDE / Math.max(w, h));
                    w = Math.max(1, Math.round(w * scale));
                    h = Math.max(1, Math.round(h * scale));
                    const canvas = document.createElement('canvas');
                    canvas.width = w;
                    canvas.height = h;
                    const pen = canvas.getContext('2d');
                    if (!pen) return '';
                    pen.drawImage(probe, 0, 0, w, h);
                    try { return canvas.toDataURL('image/jpeg', 0.8); } catch (e) { return ''; }
                })();
                if (!baja) return;
                img.dataset.broken = '';
                showThumb(img, baja);
                const stored = row || { id: String(lineId) };
                stored.id = String(lineId);
                stored.jpeg = baja;
                if (stamp) stored.serverStamp = stamp;
                saveLine(stored);
            };
            probe.onerror = function () {
                if (!img.isConnected || img.dataset.want !== url) return;
                img.dataset.broken = '1';
                if (have) showThumb(img, row.jpeg);
                else {
                    const local = tr._shot && tr._shot.url;
                    if (local) showThumb(img, local);
                }
            };
            loadDoorPhoto(url).then(function (localUrl) {
                if (!img.isConnected || img.dataset.want !== url) return;
                if (!localUrl) {
                    probe.onerror();
                    return;
                }
                probe.src = localUrl;
            });
        });
    }

    function retryBrokenThumbs() {
        document.querySelectorAll('img.batch-thumb[data-broken="1"]').forEach(function (img) {
            const tr = img.closest('tr.batch-line');
            if (tr && img.dataset.want) wantThumb(tr, img.dataset.want);
        });
    }

    function paintBatchLine(tr, line) {
        tr.dataset.line = String(line.id);
        tr.dataset.scan = String(line.scan_no || line.id || '');
        if (line.track_id) tr.dataset.track = String(line.track_id);
        tr.dataset.account = line.account || 'open';
        tr.dataset.kind = line.kind || '';
        tr.dataset.linkTo = line.link_to ? String(line.link_to) : '';
        tr.dataset.drag = line.drag ? '1' : '';
        tr.dataset.fields = JSON.stringify(line.fields || {});
        tr.dataset.face = JSON.stringify(line.face || []);
        tr.dataset.sharing = JSON.stringify(line.share || null);
        tr.dataset.place = line.place || '';
        if (line.attempt) tr.dataset.attempt = String(line.attempt);
        if (line.state) delete tr.dataset.phase;
        tr.dataset.fail = line.error || '';
        const img = tr.querySelector('img');
        if (line.thumb) tr.dataset.shot = line.thumb;
        const cardOfLine = tr.closest('.batch-card');
        rememberLine(line, cardOfLine && cardOfLine.dataset.batch);
        if (img && line.thumb) {
            const stamp = img.dataset.v || '';
            const next = line.thumb + (line.thumb.indexOf('?') >= 0 ? '&' : '?') + 'v=' + stamp;
            wantThumb(tr, next);
            if (!tr.dataset.turn) tr.dataset.turn = keptTurn(tr.dataset.line);
            img.dataset.turn = tr.dataset.turn || '';
            paintTurn(img);
        }
        const kind = tr.querySelector('.batch-kind');
        if (line.state === 'error' && line.error === 'cancelled') {
            kind.textContent = t('batch_cancel_done', 'Reading cancelled.');
        } else if (line.state === 'error') {
            kind.textContent = t('batch_failed', 'Could not be read.');
        } else if (line.kind) {
            kind.textContent = line.kind;
        } else if (line.state === 'done') {
            kind.textContent = '';
        } else {
            kind.textContent = t('batch_reading', 'Reading…');
        }
        tr.dataset.linkAway = line.link_away ? String(line.link_away) : '';
        tr.dataset.read = line.state || '';
        paintCaptureCells(tr, line);
        const placeCell = tr.querySelector('.batch-place');
        if (placeCell) {
            placeCell.textContent = '';
            const where = placeLink(line.place);
            if (where) placeCell.appendChild(where);
        }
        const noteCell = tr.querySelector('.batch-nota');
        const said = line.fields && line.fields.nota;
        if (noteCell) noteCell.textContent = said ? String(said) : '';
        if (tr.classList.contains('is-spot')) {
            const card = tr.closest('.batch-card');
            const box = card && card.querySelector('.batch-detail');
            const face = box && box.querySelector('.batch-face');
            if (face && line.fields && Object.keys(line.fields).length) {
                face.textContent = '';
                paintRowFace(face, card, tr);
                const shot = box.querySelector('.batch-photo-lg img');
                const shown = img && img.getAttribute('src');
                if (shot && shown && shot.getAttribute('src') !== shown) {
                    parkPhoto(shot, shown);
                }
            } else if (card && line.fields && Object.keys(line.fields).length) {
                tr.classList.remove('is-spot');
                showBatchFace(card, tr, true);
            }
        }
        const locked = rowLocked(tr);
        tr.classList.toggle('is-posted', locked);
        const handle = tr.querySelector('.batch-drag');
        if (handle) {
            const drags = !!line.drag;
            handle.hidden = !drags;
            handle.disabled = !!(drags && locked);
            handle.classList.toggle('is-locked', !!(drags && locked));
        }
        const stamp = [
            line.state || '',
            line.kind || '',
            line.thumb || '',
            line.link_to || '',
            line.link_away || '',
            line.error || '',
            JSON.stringify(line.fields || {}),
        ].join('\n');
        const changed = !!(tr.dataset.stamp && tr.dataset.stamp !== stamp);
        tr.dataset.stamp = stamp;
        // A refresh, including the first download of an empty card, is sync.
        // It does not clear the "already sent" mark.
        if (changed && cardOfLine) rememberLine(line, cardOfLine.dataset.batch);
        const mic = tr.querySelector('.batch-mic');
        if (mic) {
            mic.hidden = locked;
            mic.disabled = locked || !line.id;
            if (locked) mic.classList.remove('is-on');
            mic.setAttribute('aria-label', (locked && cardSays(cardOfLine, 'locked'))
                || t('batch_note', 'Voice note'));
        }
        const cam = tr.querySelector('.batch-reshoot');
        if (cam) {
            cam.hidden = locked;
            cam.disabled = locked;
            cam.classList.remove('is-lock');
            cam.innerHTML = CAMERA_ICON;
            cam.setAttribute('aria-label', (locked && cardSays(cardOfLine, 'locked'))
                || t('batch_reshoot', 'Take a new photo'));
        }
        const box = tr.querySelector('input[type="checkbox"]');
        if (!box) return;
        const card = tr.closest('.batch-card');
        if (locked) {
            box.checked = false;
            box.disabled = true;
            if (card) paintOdooMark(card);
            return;
        }
        const busy = line.state === 'queued' || line.state === 'running' || !line.state;
        box.disabled = !!(busy && !line.id);
        if (line.state === 'done' && line.fields && Object.keys(line.fields).length) {
            tr.dataset.ready = '1';
        }
        if (card) paintOdooMark(card);
        if (card && card.dataset.pick) fitPickBoxes(card);
    }

    function openFaceShot() {
        const tr = document.querySelector('tr.batch-line.is-spot');
        const li = tr && tr.closest('.batch-card');
        return li ? li.querySelector('.batch-photo-lg img') : null;
    }

    function faceZoomed() {
        const shot = openFaceShot();
        return !!(shot && shot._zoom && shot._zoom.scale > 1);
    }

    function resetFaceZoom() {
        const shot = openFaceShot();
        if (!shot) return;
        shot._zoom = { scale: 1, x: 0, y: 0 };
        paintTurn(shot);
        const frame = shot.closest('.batch-photo-lg');
        if (frame) frame.classList.remove('is-zoomed');
    }

    function foldBatchFace(li, tr) {
        const box = li.querySelector('.batch-detail');
        if (tr.classList.contains('is-spot')) spotRow(tr, true);
        if (!box) return;
        box.hidden = true;
        box.textContent = '';
    }

    function markedLineIds(li) {
        const ids = [];
        li.querySelectorAll('tr.batch-line').forEach(function (tr) {
            const box = tr.querySelector('input[type="checkbox"]');
            if (box && !box.disabled && box.checked && tr.dataset.line) {
                ids.push(tr.dataset.line);
            }
        });
        return ids;
    }

    function needMarked(li) {
        if (markedLineIds(li).length) return true;
        askNoted(t('batch_need_rows', 'Select at least one photo.'));
        return false;
    }

    function clearBatchMarks(li) {
        if (!li) return;
        li.querySelectorAll('tr.batch-line input[type="checkbox"]').forEach(function (box) {
            box.checked = false;
        });
        paintOdooMark(li);
    }

    function paintPick(li) {
        if (!li) return;
        const table = li.querySelector('table');
        const marks = li.querySelector('.batch-marks');
        const on = !!li.dataset.pick;
        if (table) table.classList.toggle('no-pick', !on);
        if (marks) marks.classList.toggle('is-off', !on);
        const hint = li.querySelector('.batch-pick-hint');
        if (hint) {
            const said = {
                share: t('batch_pick_share', 'Select photos and press Share again.'),
                reread: t('batch_pick_reread', 'Select photos and press Reread again.'),
                drop: t('batch_pick_drop', 'Select photos and press Delete again.'),
                note: t('batch_pick_note', 'Select photos and press Clear note again.'),
                unlink: cardSays(li, 'link.pick'),
            };
            hint.hidden = !on;
            hint.textContent = on ? (said[li.dataset.pick] || '') : '';
        }
        li.querySelectorAll(
            '.batch-act-share, .batch-act-reread, .batch-act-drop, '
            + '.batch-act-note, .batch-act-unlink',
        ).forEach(function (btn) {
            const role = btn.classList.contains('batch-act-share') ? 'share'
                : btn.classList.contains('batch-act-reread') ? 'reread'
                : btn.classList.contains('batch-act-drop') ? 'drop'
                : btn.classList.contains('batch-act-note') ? 'note' : 'unlink';
            btn.classList.toggle('is-on', on && li.dataset.pick === role);
        });
        fitPickBoxes(li);
    }

    function rowHasNote(tr) {
        const note = tr && tr.querySelector('.batch-nota');
        return !!(note && onlyText(note.textContent).trim());
    }

    /** A photo that can be done again: resend if it never landed, reread if it did. */
    function rowAgain(tr) {
        if (!tr || rowLocked(tr)) return false;
        if (tr.dataset.phase === 'sending' || tr.dataset.phase === 'cancelled') return false;
        // Still reading: start again. The attempt in flight is dropped.
        if (tr.dataset.phase === 'miss' || tr.dataset.phase === 'waiting') {
            return !!(tr._shot && tr._shot.url);
        }
        if (tr.dataset.read === 'error') {
            return tr.dataset.fail !== 'cancelled' && !!tr.dataset.line;
        }
        return !!tr.dataset.line;
    }

    function markedAgain(li) {
        const rows = [];
        if (!li) return rows;
        li.querySelectorAll('tr.batch-line').forEach(function (tr) {
            const box = tr.querySelector('input[type="checkbox"]');
            if (box && !box.disabled && box.checked && rowAgain(tr)) rows.push(tr);
        });
        return rows;
    }

    function rowFitsPick(tr, mode) {
        if (!tr || rowLocked(tr)) return false;
        if (mode === 'reread') return rowAgain(tr);
        if (tr.dataset.phase === 'miss' || tr.dataset.phase === 'sending'
                || tr.dataset.phase === 'waiting') return false;
        if (mode === 'note') return rowHasNote(tr);
        if (mode === 'unlink') {
            return !!tr.dataset.linkTo;
        }
        const busy = tr.dataset.read === 'queued' || tr.dataset.read === 'running' || !tr.dataset.read;
        return !(busy && !tr.dataset.line);
    }

    function fitPickBoxes(li) {
        const mode = li && li.dataset.pick;
        if (!mode) return;
        li.querySelectorAll('tr.batch-line').forEach(function (tr) {
            const box = tr.querySelector('input[type="checkbox"]');
            if (!box) return;
            const ok = rowFitsPick(tr, mode);
            if (!ok) box.checked = false;
            box.disabled = !ok;
        });
    }

    function endPick(li) {
        if (!li) return;
        delete li.dataset.pick;
        clearBatchMarks(li);
        paintPick(li);
    }

    function armPick(li, mode) {
        if (mode !== 'reread' && (!li || !li.dataset.batch || phoneDown() || linkDown)) {
            sayOffline();
            return;
        }
        if (li.dataset.pick === mode) {
            const marked = mode === 'reread' ? markedAgain(li) : markedLineIds(li);
            if (!marked.length) {
                endPick(li);
                return;
            }
            if (mode === 'share') shareBatch(li);
            else if (mode === 'reread') rereadMarked(li);
            else if (mode === 'drop') dropMarked(li);
            else if (mode === 'note') clearNotesMarked(li);
            else unlinkMarked(li);
            return;
        }
        li.dataset.pick = mode;
        clearBatchMarks(li);
        paintPick(li);
    }

    function rereadMarked(li) {
        const batchId = li.dataset.batch;
        const rows = markedAgain(li);
        if (!apiKey() || !rows.length) {
            if (!rows.length) askNoted(t('batch_need_rows', 'Select at least one photo.'));
            return;
        }
        askConfirm(t('batch_reread_marked', 'Read the marked photos again?'), function () {
            const again = [];
            rows.forEach(function (tr) {
                if ((tr.dataset.phase === 'miss' || tr.dataset.phase === 'waiting')
                        && tr._shot && tr._shot.url) {
                    sendShot(li, tr, tr._shot.url, tr._shot.place, 0);
                    return;
                }
                if (tr.dataset.line) again.push(tr.dataset.line);
            });
            endPick(li);
            if (!again.length) return;
            postJson('/secretary/batch/reread', {
                batch_id: batchId,
                line_ids: again,
            }).then(function (data) {
                if (data && data.error === 'posted') {
                    postedNote(li);
                    return;
                }
                if (!data || data.status !== 'ok') return;
                again.forEach(function (id) {
                    const tr = li.querySelector('tr[data-line="' + id + '"]');
                    if (!tr) return;
                    delete tr.dataset.ready;
                    foldBatchFace(li, tr);
                });
                armPileRead(li);
                applyBatch(li, data);
                markPileDirty(li);
                if (li.dataset.reading === '1') watchBatch(batchId);
            }).catch(function () { /* the rows stay as they were */ });
        });
    }

    function dropMarked(li) {
        const batchId = li.dataset.batch;
        const ids = markedLineIds(li);
        if (!batchId || !apiKey() || !needMarked(li)) return;
        askConfirm(t('batch_drop_marked', 'Delete the marked photos?'), function () {
            postJson('/secretary/batch/drop', {
                batch_id: batchId,
                line_ids: ids,
            }).then(function (data) {
                if (data && data.error === 'posted') {
                    postedNote(li);
                    return;
                }
                if (!data || data.status !== 'ok') return;
                ids.forEach(function (id) {
                    const tr = li.querySelector('tr[data-line="' + id + '"]');
                    if (!tr) return;
                    foldBatchFace(li, tr);
                    if (tr.parentNode) tr.parentNode.removeChild(tr);
                });
                if (!li.querySelector('tr.batch-line')) {
                    stopBatchWatch(batchId);
                    if (li.parentNode) li.parentNode.removeChild(li);
                    return;
                }
                applyBatch(li, data);
                endPick(li);
                markPileDirty(li);
            }).catch(function () { /* the rows stay */ });
        });
    }

    function markBatch(li, mode) {
        li.querySelectorAll('input[type="checkbox"]').forEach(function (box) {
            if (box.disabled) return;
            if (mode === 'all') box.checked = true;
            else if (mode === 'none') box.checked = false;
            else box.checked = !box.checked;
        });
        paintOdooMark(li);
    }

    function photoToken(tr) {
        const img = tr && tr.querySelector('img');
        return (img && img.dataset.v) || '';
    }

    function pileSig(li) {
        const rows = [];
        if (!li) return '';
        li.querySelectorAll('tr.batch-line').forEach(function (tr) {
            let fields = null;
            try { fields = JSON.parse(tr.dataset.fields || 'null'); } catch (e) { fields = null; }
            if (!fields || !Object.keys(fields).length) return;
            rows.push({
                id: tr.dataset.line || '',
                kind: tr.dataset.kind || '',
                fields: fields,
                photo: photoToken(tr),
                link: tr.dataset.linkTo || '',
            });
        });
        rows.sort(function (a, b) {
            return String(a.id).localeCompare(String(b.id));
        });
        return rows.length ? JSON.stringify(rows) : '';
    }

    /** Rows the last send named. Empty when the mark is missing or not a list. */
    function sentSigRows(sig) {
        if (!sig) return null;
        let sent;
        try { sent = JSON.parse(sig); } catch (e) { return null; }
        return Array.isArray(sent) ? sent : null;
    }

    /** A reading the last send did not include. Same row, new text, still new. */
    function pileGrew(li) {
        if (!li || !li.dataset.sentSig || li.dataset.sentDirty === '1') return false;
        const sent = sentSigRows(li.dataset.sentSig);
        if (!sent) return false;
        const had = {};
        sent.forEach(function (row) {
            if (row && row.id != null && String(row.id)) had[String(row.id)] = true;
        });
        let grew = false;
        li.querySelectorAll('tr.batch-line').forEach(function (tr) {
            if (grew || !tr.dataset.line) return;
            let fields = null;
            try { fields = JSON.parse(tr.dataset.fields || 'null'); } catch (e) { fields = null; }
            if (!fields || !Object.keys(fields).length) return;
            if (!had[String(tr.dataset.line)]) grew = true;
        });
        return grew;
    }

    function alreadySent(li) {
        return !!(li && li.dataset.sentDirty !== '1' && li.dataset.sentSig);
    }

    function paintOdooMark(li) {
        const btn = li && li.querySelector('.batch-odoo');
        if (!btn) return;
        const sig = pileSig(li);
        const sent = alreadySent(li);
        const busy = li.dataset.delivering === '1';
        btn.disabled = busy;
        btn.classList.toggle('is-busy', busy);
        btn.classList.toggle('is-sent', sent && !busy);
        btn.classList.toggle('is-pending', !!(sig && !sent) && !busy);
        btn.classList.toggle('is-locked', phoneLocked());
        btn.setAttribute('aria-pressed', sent ? 'true' : 'false');
    }

    function armPhotoSwipe(frame, li, tr) {
        const shot = frame.querySelector('img');
        if (!shot) return;
        shot._zoom = { scale: 1, x: 0, y: 0 };
        const pts = {};
        let pinch = null;
        let pan = null;
        let moved = false;
        function keys() { return Object.keys(pts); }
        function gap() {
            const both = keys();
            const a = pts[both[0]];
            const b = pts[both[1]];
            const dx = a.x - b.x;
            const dy = a.y - b.y;
            return Math.sqrt(dx * dx + dy * dy) || 1;
        }
        on(frame, 'pointerdown', function (ev) {
            if (ev.target.closest && ev.target.closest('button')) return;
            pts[ev.pointerId] = { x: ev.clientX, y: ev.clientY };
            const z = shot._zoom;
            if (keys().length >= 2) {
                frame.classList.add('is-pinching');
                pinch = { d: gap(), scale: z.scale };
                pan = null;
                try { frame.setPointerCapture(ev.pointerId); } catch (e) { /* old webview */ }
            } else if (z.scale > 1) {
                try { frame.setPointerCapture(ev.pointerId); } catch (e) { /* old webview */ }
                pan = { x: ev.clientX, y: ev.clientY, ox: z.x, oy: z.y };
            }
        });
        on(frame, 'pointermove', function (ev) {
            if (!pts[ev.pointerId]) return;
            pts[ev.pointerId] = { x: ev.clientX, y: ev.clientY };
            const z = shot._zoom;
            if (keys().length >= 2 && pinch) {
                z.scale = Math.min(4, Math.max(1, pinch.scale * (gap() / pinch.d)));
                if (z.scale === 1) {
                    z.x = 0;
                    z.y = 0;
                }
                moved = true;
                paintTurn(shot);
                frame.classList.toggle('is-zoomed', z.scale > 1);
                return;
            }
            if (!pan || z.scale <= 1) return;
            moved = true;
            z.x = pan.ox + (ev.clientX - pan.x);
            z.y = pan.oy + (ev.clientY - pan.y);
            paintTurn(shot);
        });
        function up(ev) {
            delete pts[ev.pointerId];
            if (keys().length < 2) pinch = null;
            if (keys().length) return;
            pan = null;
            frame.classList.remove('is-pinching');
            if (moved) {
                frame.dataset.gesture = '1';
                moved = false;
            }
        }
        on(frame, 'pointerup', up);
        on(frame, 'pointercancel', up);
    }

    function showBatchFace(li, tr, keepHistory) {
        const box = li.querySelector('.batch-detail');
        if (!box) return;
        // The row you are reading, same brown line as a notice. A second
        // tap on it folds the detail and clears the line.
        if (tr.classList.contains('is-spot')) {
            foldBatchFace(li, tr);
            if (!keepHistory && !closingFromPop) leaveLayer('batch-face');
            return;
        }
        let fields = null;
        try { fields = JSON.parse(tr.dataset.fields || 'null'); } catch (e) { fields = null; }
        if (!fields || !Object.keys(fields).length) return;
        const hadFace = !!document.querySelector('tr.batch-line.is-spot');
        if (hadFace) {
            document.querySelectorAll('.batch-card').forEach(function (card) {
                const open = card.querySelector('tr.batch-line.is-spot');
                if (open) foldBatchFace(card, open);
            });
        }
        spotRow(tr);
        box.hidden = false;
        box.textContent = '';
        const img = tr.querySelector('img');
        if (img && img.src) {
            const frame = document.createElement('span');
            frame.className = 'batch-photo-lg';
            const shot = document.createElement('img');
            shot.src = img.src;
            shot.alt = '';
            shot.dataset.turn = tr.dataset.turn || '';
            shot.dataset.line = tr.dataset.line || '';
            paintTurn(shot);
            const turnBack = turnButton(shot, false);
            const turn = turnButton(shot, true);
            on(shot, 'click', function (ev) {
                ev.preventDefault();
                ev.stopPropagation();
                if (frame.dataset.gesture === '1') {
                    frame.dataset.gesture = '';
                    return;
                }
                if (shot._zoom && shot._zoom.scale > 1) return;
                foldBatchFace(li, tr);
                if (!closingFromPop) leaveLayer('batch-face');
            });
            frame.appendChild(shot);
            frame.appendChild(turnBack);
            frame.appendChild(turn);
            armPhotoSwipe(frame, li, tr);
            box.appendChild(frame);
        }
        const face = document.createElement('div');
        face.className = 'batch-face';
        box.appendChild(face);
        paintRowFace(face, li, tr);
        // One history step for the open face. A paint refresh keeps it.
        if (!keepHistory && !hadFace) enterLayer('batch-face');
    }

    function paintBatch(batchId, count, code) {
        const li = document.createElement('li');
        li.className = 'assistant batch-card';
        li.dataset.batch = String(batchId);
        const card = captureCard(code);
        li.dataset.capture = card.code;
        const details = document.createElement('details');
        details.open = true;
        const summary = document.createElement('summary');
        summary.className = 'draft-head';
        details.appendChild(summary);
        const tools = document.createElement('div');
        tools.className = 'inbox-toolbar batch-head-tools';
        const marks = document.createElement('span');
        marks.className = 'batch-marks is-off';
        [
            ['all', 'select_all', 'All'],
            ['none', 'select_none', 'None'],
            ['invert', 'invert', 'Invert'],
        ].forEach(function (spec) {
            const btn = document.createElement('button');
            btn.type = 'button';
            btn.textContent = t(spec[1], spec[2]);
            on(btn, 'click', function (ev) {
                ev.preventDefault();
                ev.stopPropagation();
                markBatch(li, spec[0]);
            });
            marks.appendChild(btn);
        });
        const odoo = document.createElement('button');
        odoo.type = 'button';
        odoo.className = 'batch-odoo';
        odoo.setAttribute('aria-label', 'odoo');
        const odooIcon = document.createElement('img');
        odooIcon.src = '/secretary/odoo.png';
        odooIcon.alt = '';
        odoo.appendChild(odooIcon);
        odoo.appendChild(document.createTextNode('odoo'));
        const sentMark = document.createElement('span');
        sentMark.className = 'batch-odoo-sent';
        sentMark.setAttribute('aria-hidden', 'true');
        sentMark.textContent = '✓';
        odoo.appendChild(sentMark);
        on(odoo, 'click', function (ev) {
            ev.preventDefault();
            ev.stopPropagation();
            if (li.dataset.delivering === '1') return;
            if (phoneLocked()) {
                showAccreditation();
                return;
            }
            sendBatch(li);
        });
        tools.appendChild(marks);
        tools.appendChild(odoo);
        details.appendChild(tools);
        const wrap = document.createElement('div');
        wrap.className = 'table-wrap';
        const table = document.createElement('table');
        table.className = 'batch-table no-grip no-pick';
        const thead = document.createElement('thead');
        const headRow = document.createElement('tr');
        const capCols = card.columns || [];
        const placed = capCols.some(function (col) { return col.key === 'place'; });
        const heads = ['', '', '', '', '', card.kind || ''].concat(
            capCols.map(function (col) {
                return col.key === 'place' ? t('place', 'Location') : col.label;
            }),
            placed ? [] : [t('place', 'Location')],
            [t('batch_col_note', 'Note')],
        );
        heads.forEach(function (label, index) {
            const th = document.createElement('th');
            if (index === 0) th.className = 'batch-grip';
            if (index === 1) th.className = 'batch-pick';
            if (index === 2) th.className = 'batch-photo';
            if (index === 3 || index === 4) th.className = 'batch-tool';
            th.textContent = label;
            headRow.appendChild(th);
        });
        thead.appendChild(headRow);
        table.appendChild(thead);
        const slots = [];
        for (let i = 0; i < count; i += 1) {
            const tr = batchRow(card);
            batchBody(table).appendChild(tr);
            slots.push(tr);
        }
        wrap.appendChild(table);
        details.appendChild(wrap);
        const pickHint = document.createElement('p');
        pickHint.className = 'batch-pick-hint';
        pickHint.hidden = true;
        details.appendChild(pickHint);
        const bar = document.createElement('div');
        bar.className = 'batch-bar';
        const main = document.createElement('div');
        main.className = 'batch-bar-main';
        if (card.share) main.appendChild(batchAct('share', SHARE, 'share', 'Share', function () {
            armPick(li, 'share');
        }));
        main.appendChild(batchAct(
            'reread', REREAD_ICON, 'batch_reread_marked',
            'Read the marked photos again?',
            function () { armPick(li, 'reread'); },
        ));
        main.appendChild(batchAct(
            'drop', TRASH_ICON, 'batch_drop_marked',
            'Delete the marked photos?',
            function () { armPick(li, 'drop'); },
        ));
        main.appendChild(batchAct(
            'note', MIC_OFF_ICON, 'batch_clear_note',
            'Delete this voice note?',
            function () { armPick(li, 'note'); },
        ));
        if (card.link) main.appendChild(batchAct(
            'unlink', UNLINK_ICON, 'batch_unlink',
            'Unlink',
            function () { armPick(li, 'unlink'); },
        ));
        bar.appendChild(main);
        bar.appendChild(batchAct('add', PLUS_ICON, 'batch_add', 'Add photos', function () {
            scanPile = li.dataset.batch || '';
            askPhoto(scanInput());
        }));
        details.appendChild(bar);
        const detail = document.createElement('div');
        detail.className = 'batch-detail';
        detail.hidden = true;
        details.appendChild(detail);
        li.appendChild(details);
        li._batchSlots = slots;
        paintBatchTitle(li, count > 0);
        if (els.log) els.log.appendChild(li);
        stampCard(li);
        scrollThread();
        unstickThread();
        return li;
    }

    /**
     * Folded or open, the title says whether this pile is still reading.
     * The name stays. The dots and the gerund go when the last row lands.
     */
    function paintBatchTitle(li, live) {
        const summary = li && li.querySelector('summary.draft-head');
        if (!summary) return;
        const num = summary.querySelector('.card-num');
        summary.textContent = '';
        if (num) {
            summary.appendChild(num);
            summary.appendChild(document.createTextNode(' '));
        }
        summary.appendChild(document.createTextNode(captureCard(li.dataset.capture).label));
        if (li.dataset.where && li.dataset.place) {
            summary.appendChild(document.createTextNode(' '));
            const link = document.createElement('a');
            link.className = 'place-link place-title';
            link.href = li.dataset.place;
            link.target = '_blank';
            link.rel = 'noopener';
            link.textContent = li.dataset.where;
            on(link, 'click', function (ev) { ev.stopPropagation(); });
            on(link, 'pointerdown', function (ev) { ev.stopPropagation(); });
            summary.appendChild(link);
        }
        if (!live) {
            summary.removeAttribute('aria-busy');
            paintTalkToken();
            return;
        }
        summary.setAttribute('aria-busy', 'true');
        summary.appendChild(document.createTextNode(' '));
        summary.appendChild(waitDots(t('batch_reading', 'Reading…')));
        summary.appendChild(document.createTextNode(' '));
        const word = document.createElement('span');
        word.className = 'batch-state';
        word.textContent = t('batch_reading', 'Reading…');
        summary.appendChild(word);
        paintTalkToken();
    }

    function applyBatch(li, data, who) {
        // 'watch' is the reading's own poll. Anything else is a side job:
        // it may paint rows, and it must not close or invalidate the read.
        const watch = who === 'watch';
        if (!li || !data) return;
        // A delete or a cancel must win over a status that left earlier
        // and still has the row on Reading. A local spare does not.
        if (data.batch_id && who !== 'local') {
            batchPullGen[data.batch_id] = (batchPullGen[data.batch_id] || 0) + 1;
        }
        if (Object.prototype.hasOwnProperty.call(data, 'delivered_sig')) {
            if (li.dataset.sentDirty !== '1' && !li.dataset.sentSig) {
                const incoming = data.delivered_sig || '';
                if (sentSigRows(incoming)) {
                    li.dataset.sentSig = incoming;
                    rememberPile(li);
                }
            }
        }
        const lines = data.lines || [];
        const spot = pileSpot(lines);
        li.dataset.place = spot.place || '';
        li.dataset.where = spot.where || '';
        if (spot.place && !spot.where && li.dataset.whereWait !== '1') {
            li.dataset.whereWait = '1';
            window.setTimeout(function () {
                pullBatch(li.dataset.batch, li);
            }, 4000);
        }
        const slots = li._batchSlots || [];
        const table = li.querySelector('table');
        const hadRows = !!li.querySelector('tr.batch-line[data-line]');
        lines.forEach(function (line, index) {
            let tr = li.querySelector('tr[data-line="' + line.id + '"]');
            let known = !!tr;
            if (!tr && line.attempt) {
                tr = li.querySelector('tr[data-attempt="' + line.attempt + '"]');
                if (tr) known = true;
            }
            if (!tr && slots[index] && !slots[index].dataset.line && !slots[index].dataset.attempt) {
                tr = slots[index];
                if (tr) known = true;
            }
            if (!tr && table) {
                tr = batchRow(captureCard(li.dataset.capture));
                batchBody(table).appendChild(tr);
            }
            if (tr) paintBatchLine(tr, line);
            // A sheet that shows up after the send is a new row. The
            // previous send does not cover it. A reload paints rows the
            // card already stored, and that is not a new sheet.
            if (watch && hadRows && !known && (line.account || 'open') === 'open'
                    && li.dataset.sentSig && li.dataset.sentDirty !== '1') {
                markPileDirty(li);
            }
        });
        // The other photo was already on the card, still reading, so it is
        // not a new row. Its reading still was not in the send. A first
        // download after opening the card is not that reading.
        if (watch && pileGrew(li)) markPileDirty(li);
        // The local copy is only a spare. A row the server no longer
        // has was deleted; painting it again made it look corrupt.
        if (who !== 'local') {
            const seen = {};
            lines.forEach(function (line) {
                if (line && line.id != null) seen[String(line.id)] = true;
            });
            li.querySelectorAll('tr.batch-line[data-line]').forEach(function (tr) {
                const id = tr.dataset.line;
                if (!id || seen[id]) return;
                if (tr.dataset.phase === 'sending' || tr.dataset.phase === 'waiting') return;
                foldBatchFace(li, tr);
                if (tr.parentNode) tr.parentNode.removeChild(tr);
                forgetLine(id);
            });
        }
        seatPairs(li, lines);
        const serverLive = lines.some(function (line) {
            return line.state === 'queued' || line.state === 'running' || !line.state;
        });
        const live = serverLive || localStill(li);
        const head = li.querySelector('summary.draft-head');
        const wasLive = !!(head && head.getAttribute('aria-busy') === 'true');
        const armed = wasLive || li.dataset.reading === '1';
        if (!watch && live && li.dataset.reading === '1') {
            if (data.batch_id && !batchWatch[data.batch_id]) {
                watchBatch(data.batch_id, li);
            }
            paintBatchTitle(li, true);
            stampLiveBatches();
            return;
        }
        if (live) {
            li.dataset.reading = '1';
            if (data.batch_id && !batchWatch[data.batch_id]) {
                watchBatch(data.batch_id, li);
            }
        }
        if (!live && (lines.length || hadShots(li))) {
            stopBatchWatch(data.batch_id);
            if (watch && armed && !anyMiss(li) && !anyWaiting(li) && lines.length && li.dataset.heard !== '1') {
                li.dataset.heard = '1';
                delete li.dataset.reading;
                batchHeard(data);
            } else {
                delete li.dataset.reading;
                if (lines.length && !serverLive) li.dataset.heard = '1';
            }
        }
        paintBatchTitle(li, live);
        stampLiveBatches();
    }

    /** A linked row sits under the row it is linked to. The two share one mark. */
    function seatPairs(li, lines) {
        const table = li.querySelector('table');
        const body = table && batchBody(table);
        if (!body) return;
        lines.forEach(function (line) {
            const tr = li.querySelector('tr[data-line="' + line.id + '"]');
            if (tr) body.appendChild(tr);
        });
        li.querySelectorAll('tr.batch-line').forEach(function (tr) {
            tr.classList.remove('is-pair', 'is-pair-tail');
        });
        lines.forEach(function (line) {
            if (!line.link_to) return;
            const tail = li.querySelector('tr[data-line="' + line.id + '"]');
            const head = li.querySelector('tr[data-line="' + line.link_to + '"]');
            if (!tail || !head || !head.parentNode) return;
            head.parentNode.insertBefore(tail, head.nextSibling);
            head.classList.add('is-pair');
            tail.classList.add('is-pair-tail');
        });
        paintGrip(li);
    }

    /** The drag column exists only while a row that drags is in the pile. */
    function paintGrip(li) {
        const table = li.querySelector('table');
        if (!table) return;
        const any = li.querySelector('tr.batch-line[data-drag="1"]');
        table.classList.toggle('no-grip', !any);
    }

    function markPileDirty(li) {
        if (!li) return;
        li.dataset.sentSig = '';
        li.dataset.sentDirty = '1';
        paintOdooMark(li);
        rememberPile(li);
    }

    function markChecked(li, id) {
        const tr = li && li.querySelector('tr[data-line="' + id + '"]');
        const box = tr && tr.querySelector('input[type="checkbox"]');
        if (!box || box.disabled) return;
        box.checked = true;
        paintOdooMark(li);
    }

    /** A read is on. The cue waits until none of the rows still say Reading. */
    function armPileRead(li) {
        if (!li) return;
        delete li.dataset.heard;
        li.dataset.reading = '1';
        paintBatchTitle(li, true);
    }

    /** The captures are in. One beep, however many photos or one clip. */
    function captureCue() {
        if (appInFront()) playCue('up');
    }

    /** One result. In front, the ready cue. Away, the pocket note. */
    function resultCue(text) {
        if (appInFront()) return playCue('ready', false, true);
        if (text) tellPocket(text);
        return Promise.resolve();
    }

    /** The pile finished. One cue for every row that was reading; the kind says the words. */
    function batchHeard(data) {
        resultCue((data && data.capture && data.capture.ready) || '');
    }

    function pullBatch(batchId, li, who) {
        if (!li) {
            const sel = '.batch-card[data-batch="' + batchId + '"]';
            li = (els.log && els.log.querySelector(sel)) || document.querySelector(sel);
        }
        if (!li || !apiKey()) return;
        const gen = (batchPullGen[batchId] || 0) + 1;
        batchPullGen[batchId] = gen;
        postJson('/secretary/batch/status', { batch_id: batchId }).then(function (data) {
            if (batchPullGen[batchId] !== gen) return;
            if (data && data.status === 'ok') applyBatch(li, data, who || 'watch');
        }).catch(function () { /* the next look asks again */ });
    }

    function stopBatchWatch(batchId) {
        const timer = batchWatch[batchId];
        if (timer) window.clearInterval(timer);
        delete batchWatch[batchId];
        stampLiveBatches();
    }

    function restoreBatch(batchId, code) {
        const li = paintBatch(batchId, 0, code);
        loadPile(batchId).then(function (pack) {
            if (!li.isConnected) return;
            if (pack && pack.sentSig) {
                li.dataset.sentSig = pack.sentSig;
                delete li.dataset.sentDirty;
            }
            return cardStore('lines', 'readonly', function (store, done) {
                const all = store.getAll();
                all.onsuccess = function () { done(all.result || []); };
            }).then(function (rows) {
                if (!li.isConnected || !rows) return;
                const lines = [];
                rows.forEach(function (row) {
                    if (!row || !row.line) return;
                    if (String(row.batchId || '') !== String(batchId)) return;
                    lines.push(row.line);
                });
                if (lines.length) {
                    applyBatch(li, {
                        batch_id: batchId,
                        lines: lines,
                        delivered_sig: (pack && pack.sentSig) || '',
                    }, 'local');
                    lines.forEach(function (line) {
                        const tr = li.querySelector('tr[data-line="' + line.id + '"]');
                        const img = tr && tr.querySelector('img');
                        if (!img || img.getAttribute('src')) return;
                        loadLine(line.id).then(function (row) {
                            if (row && row.jpeg) showThumb(img, row.jpeg);
                        });
                    });
                }
                paintOdooMark(li);
            });
        }).then(function () {
            if (li.isConnected) watchBatch(batchId, li);
        }, function () {
            if (li.isConnected) watchBatch(batchId, li);
        });
    }

    function hasNativeShell() {
        try {
            return !!(window.AndroidNotes || AndroidNotes);
        } catch (e) {
            return false;
        }
    }

    /** Still on its way up or still being read. A finished pile must not stay.

        The shell reads this list when the app goes to the back. A photo
        still leaving the phone lands and is read with nobody in front, so
        it counts. The shell only rings for a row it saw being read, so a
        pile already read is not announced again.
        */
    function pileStillReading(li) {
        if (!li || li.dataset.heard === '1') return false;
        if (localStill(li)) return true;
        return !!li.querySelector('tr[data-read="queued"], tr[data-read="running"]');
    }

    function stampLiveBatches() {
        const ids = [];
        document.querySelectorAll('.batch-card').forEach(function (li) {
            if (pileStillReading(li) && li.dataset.batch) {
                ids.push(String(li.dataset.batch));
            }
        });
        try {
            if (ids.length) localStorage.setItem(BATCHES, ids.join(','));
            else localStorage.removeItem(BATCHES);
        } catch (e) { /* ignore */ }
    }

    function watchBatch(batchId, li) {
        pullBatch(batchId, li);
        if (batchWatch[batchId]) return;
        batchWatch[batchId] = window.setInterval(function () {
            if (!appInFront()) return;
            pullBatch(batchId);
        }, 3000);
        stampLiveBatches();
    }

    window.addEventListener('online', function () {
        linkDown = false;
        paintLinkButton();
        retryBrokenThumbs();
        refreshBatches();
        resendWaiting();
    });

    function refreshBatches() {
        const who = hasNativeShell() ? 'peek' : 'watch';
        document.querySelectorAll('.batch-card').forEach(function (li) {
            if (li.dataset.batch) pullBatch(li.dataset.batch, li, who);
        });
    }

    function keptTurn(lineId) {
        if (!lineId) return '';
        try {
            return sessionStorage.getItem('secretary_turn_' + lineId) || '';
        } catch (e) {
            return '';
        }
    }

    function keepTurn(lineId, deg) {
        if (!lineId) return;
        try {
            const key = 'secretary_turn_' + lineId;
            if (deg) sessionStorage.setItem(key, deg);
            else sessionStorage.removeItem(key);
        } catch (e) { /* private mode */ }
    }

    function photoTurn(img) {
        const n = Number(img && img.dataset.turn) || 0;
        return ((n % 360) + 360) % 360;
    }

    function paintTurn(img) {
        if (!img) return;
        const turn = photoTurn(img);
        const z = img._zoom;
        const spin = turn ? ' rotate(' + turn + 'deg)' : '';
        if (z && (z.scale !== 1 || z.x || z.y)) {
            img.style.transform = 'translate(' + z.x + 'px,' + z.y + 'px) scale(' + z.scale + ')' + spin;
        } else {
            img.style.transform = spin;
        }
    }

    function turnButton(shot, clockwise) {
        const turn = document.createElement('button');
        turn.type = 'button';
        turn.className = 'batch-turn' + (clockwise ? '' : ' is-ccw');
        turn.setAttribute('aria-label', clockwise
            ? t('batch_turn', 'Turn clockwise')
            : t('batch_turn_ccw', 'Turn counter-clockwise'));
        turn.innerHTML = clockwise ? TURN_CW : TURN_CCW;
        on(turn, 'click', function (ev) {
            ev.preventDefault();
            ev.stopPropagation();
            if (shot._zoom && shot._zoom.scale > 1) return;
            bakeTurn(shot, clockwise);
        });
        return turn;
    }

    function turnQuarter(src, clockwise) {
        return new Promise(function (resolve) {
            const pic = new Image();
            pic.onload = function () {
                const canvas = document.createElement('canvas');
                canvas.width = pic.height;
                canvas.height = pic.width;
                const pen = canvas.getContext('2d');
                if (!pen) {
                    resolve('');
                    return;
                }
                pen.translate(canvas.width / 2, canvas.height / 2);
                pen.rotate((clockwise ? 1 : -1) * Math.PI / 2);
                pen.drawImage(pic, -pic.width / 2, -pic.height / 2);
                resolve(canvas.toDataURL('image/jpeg', 0.9));
            };
            pic.onerror = function () { resolve(''); };
            pic.src = src;
        });
    }

    function parkPhoto(shot, src) {
        if (!shot || !src || shot.getAttribute('src') === src) return;
        const frame = shot.closest('.batch-photo-lg') || shot;
        const scroller = frame.closest('.thread');
        const before = frame.getBoundingClientRect();
        const mid = before.top + before.height / 2;
        if (before.height) shot.style.minHeight = before.height + 'px';
        let placed = false;
        const place = function () {
            if (placed) return;
            placed = true;
            shot.style.minHeight = '';
            const now = frame.getBoundingClientRect();
            const shift = (now.top + now.height / 2) - mid;
            if (scroller && shift) scroller.scrollTop += shift;
        };
        const pre = new Image();
        pre.onload = function () {
            shot.addEventListener('load', place, { once: true });
            shot.addEventListener('error', place, { once: true });
            shot.src = src;
        };
        pre.onerror = function () { shot.style.minHeight = ''; };
        pre.src = src;
    }

    function bakeTurn(img, clockwise) {
        const lineId = img && img.dataset.line;
        const tr = lineId && document.querySelector(
            'tr.batch-line[data-line="' + lineId + '"]',
        );
        const li = tr && tr.closest('.batch-card');
        if (!tr || !li) return Promise.resolve();
        const src = tr.dataset.shot || img.src;
        return loadDoorPhoto(src).then(function (local) {
            return turnQuarter(local || '', clockwise !== false);
        }).then(function (jpeg) {
            if (!jpeg) return null;
            return postJson('/secretary/batch/turn', {
                batch_id: li.dataset.batch,
                line_id: lineId,
                image: jpeg,
            }).then(function (data) {
                if (!data || data.status !== 'ok') return null;
                tr.dataset.turn = '';
                img.dataset.turn = '';
                keepTurn(lineId, '');
                paintTurn(img);
                parkPhoto(img, jpeg);
                const thumb = tr.querySelector('img');
                if (thumb && thumb !== img) {
                    thumb.dataset.turn = '';
                    thumb.dataset.v = String(Date.now());
                    thumb.style.transform = '';
                    thumb.src = jpeg;
                }
                const fresh = (data.lines || []).filter(function (row) {
                    return String(row.id) === String(lineId);
                })[0];
                if (fresh) keepScreen(jpeg, fresh);
                markPileDirty(li);
                return data;
            });
        });
    }

    function disarmLineNote() {
        noteRec = null;
        resetLineMics();
        paintTalk();
    }

    function toggleLineNote(li, tr) {
        if (transcribing) return;
        if (noteRec) {
            if (noteRec.tr !== tr) return;
            if (recognizing) {
                noteDiscard = true;
                stopListen();
                return;
            }
            disarmLineNote();
            return;
        }
        if (recognizing || !tr.dataset.line) return;
        noteRec = { li: li, tr: tr };
        const btn = tr.querySelector('.batch-mic');
        if (btn) btn.classList.add('is-on');
        paintTalk();
    }

    function armNoteClear(cell, tr) {
        on(cell, 'contextmenu', function (ev) { ev.preventDefault(); });
        on(cell, 'click', function (ev) {
            const li = tr.closest('.batch-card');
            if (cell.classList.contains('is-ask')) {
                ev.preventDefault();
                ev.stopPropagation();
                openAsk(cell, tr);
                return;
            }
            if (cell.classList.contains('batch-kind') && tr.dataset.phase === 'sending') {
                ev.preventDefault();
                ev.stopPropagation();
                askConfirm(t('batch_cancel_send', 'Cancel this send?'), function () {
                    cancelShot(li, tr);
                });
                return;
            }
            if (cell.classList.contains('batch-kind') && tr.dataset.line
                    && (tr.dataset.read === 'queued' || tr.dataset.read === 'running'
                        || !tr.dataset.read)) {
                ev.preventDefault();
                ev.stopPropagation();
                askConfirm(t('batch_cancel_read', 'Cancel this reading?'), function () {
                    cancelLineRead(li, tr);
                });
                return;
            }
            if (li) showBatchFace(li, tr);
        });
    }

    async function cancelLineRead(li, tr) {
        if (!li || !tr) return;
        try {
            const data = await postJson('/secretary/batch/cancel', {
                batch_id: li.dataset.batch,
                line_id: tr.dataset.line,
            });
            if (!data || data.status !== 'ok') return;
            applyBatch(li, data);
        } catch (e) { /* the row stays on Reading */ }
    }

    function armLinkDrag(handle, tr) {
        on(handle, 'pointerdown', function (ev) {
            if (handle.hidden || handle.disabled || rowLocked(tr)) return;
            ev.preventDefault();
            ev.stopPropagation();
            const pid = ev.pointerId;
            try { handle.setPointerCapture(pid); } catch (e) { /* old webview */ }
            tr.classList.add('is-dragging');
            function clearDrop() {
                document.querySelectorAll('tr.batch-line.is-drop').forEach(function (row) {
                    row.classList.remove('is-drop');
                });
            }
            function move(e) {
                if (e.pointerId !== pid) return;
                clearDrop();
                const under = document.elementFromPoint(e.clientX, e.clientY);
                const hit = under && under.closest && under.closest('tr.batch-line');
                if (!hit || hit === tr) return;
                if (hit.dataset.drag === '1') return;
                if (!hit.dataset.kind || rowLocked(hit)) return;
                hit.classList.add('is-drop');
            }
            function up(e) {
                handle.removeEventListener('pointermove', move);
                handle.removeEventListener('pointerup', up);
                handle.removeEventListener('pointercancel', up);
                try { handle.releasePointerCapture(pid); } catch (err) { /* old webview */ }
                const hit = document.querySelector('tr.batch-line.is-drop');
                tr.classList.remove('is-dragging');
                clearDrop();
                if (!hit || (e && e.type === 'pointercancel')) return;
                const li = tr.closest('.batch-card');
                if (li) linkRows(li, tr, hit);
            }
            handle.addEventListener('pointermove', move);
            handle.addEventListener('pointerup', up);
            handle.addEventListener('pointercancel', up);
        });
    }

    async function linkRows(li, tr, hit) {
        const there = hit.closest('.batch-card');
        const moved = !!(there && there !== li);
        try {
            const data = await postJson('/secretary/batch/link', {
                batch_id: li.dataset.batch,
                line_id: tr.dataset.line,
                target_id: hit.dataset.line,
            });
            if (data && data.error === 'posted') {
                postedNote(li);
                return;
            }
            if (data && data.error === 'amount') {
                const said = cardSays(li, 'link.amount');
                if (said) askNoted(said);
                return;
            }
            if (!data || data.status !== 'ok') return;
            const lineId = tr.dataset.line;
            const targetId = hit.dataset.line;
            if (moved && tr.parentNode) tr.parentNode.removeChild(tr);
            applyBatch(li, data);
            markPileDirty(li);
            if (moved && data.dest) {
                applyBatch(there, data.dest);
                markPileDirty(there);
                markChecked(there, lineId);
                markChecked(there, targetId);
                return;
            }
            markChecked(li, lineId);
            markChecked(li, targetId);
        } catch (e) { /* the row stays loose */ }
    }

    function runMarked(li, ids, ask, step) {
        if (!li.dataset.batch || !apiKey() || !ids.length) {
            needMarked(li);
            return;
        }
        askConfirm(ask, function () {
            let chain = Promise.resolve(null);
            ids.forEach(function (id) {
                chain = chain.then(function (prev) {
                    if (prev === false) return false;
                    return step(id);
                });
            });
            chain.then(function (data) {
                if (!data) return;
                applyBatch(li, data);
                endPick(li);
                markPileDirty(li);
            }).catch(function () { /* the rows stay */ });
        });
    }

    function clearNotesMarked(li) {
        const ids = markedLineIds(li).filter(function (id) {
            const tr = li.querySelector('tr[data-line="' + id + '"]');
            return rowFitsPick(tr, 'note');
        });
        runMarked(li, ids, t('batch_clear_notes', 'Delete the marked voice notes?'), function (id) {
            return postJson('/secretary/batch/note', {
                batch_id: li.dataset.batch,
                line_id: id,
                text: '',
            }).then(function (data) {
                if (data && data.error === 'posted') {
                    postedNote(li);
                    return false;
                }
                if (!data || data.status !== 'ok') return false;
                return data;
            });
        });
    }

    function unlinkMarked(li) {
        const ids = markedLineIds(li).filter(function (id) {
            const tr = li.querySelector('tr[data-line="' + id + '"]');
            return rowFitsPick(tr, 'unlink');
        });
        runMarked(li, ids, cardSays(li, 'link.ask'), function (id) {
            return postJson('/secretary/batch/unlink', {
                batch_id: li.dataset.batch,
                line_id: id,
            }).then(function (data) {
                if (data && data.error === 'posted') {
                    postedNote(li);
                    return false;
                }
                if (!data || data.status !== 'ok') return false;
                return data;
            });
        });
    }

    async function finishLineNote(job, blob) {
        if (!job || !blob || blob.size < 256) return;
        // A note is not a talk turn. The global flag would freeze the
        // phone, and the reading of this pile has its own watcher.
        try {
            const text = await transcribeBlob(blob, { alone: true });
            if (!text) return;
            const data = await postJson('/secretary/batch/note', {
                batch_id: job.li.dataset.batch,
                line_id: job.tr.dataset.line,
                text: text,
            });
            if (data && data.error === 'posted') {
                postedNote(job.li);
                return;
            }
            if (!data || data.status !== 'ok') return;
            const noteCell = job.tr.querySelector('.batch-nota');
            if (noteCell) noteCell.textContent = text;
            applyBatch(job.li, data, true);
            markPileDirty(job.li);
            resultCue(text);
        } catch (e) { /* the row stays; the read keeps polling */ }
    }

    const SEND_MS = 90000;

    function newAttempt() {
        return Date.now().toString(36) + Math.random().toString(36).slice(2, 10);
    }

    function eachShot(li, go) {
        if (!li) return;
        li.querySelectorAll('tr.batch-line').forEach(go);
    }

    /** A photo is still leaving the phone. The pile is not finished. */
    function localStill(li) {
        let out = false;
        eachShot(li, function (tr) {
            if (tr.dataset.phase === 'sending') out = true;
        });
        return out;
    }

    /** Still on the phone, waiting for a link. Ready must not sound over it. */
    function anyWaiting(li) {
        let out = false;
        eachShot(li, function (tr) {
            if (tr.dataset.phase === 'waiting') out = true;
        });
        return out;
    }

    /** One photo never landed. Ready must not sound over it. */
    function anyMiss(li) {
        let out = false;
        eachShot(li, function (tr) {
            if (tr.dataset.phase === 'miss') out = true;
        });
        return out;
    }

    function hadShots(li) {
        let out = false;
        eachShot(li, function (tr) {
            if (tr.dataset.phase || tr.dataset.attempt) out = true;
        });
        return out;
    }

    function paintShotPhase(tr) {
        const kind = tr && tr.querySelector('.batch-kind');
        if (!kind) return;
        const phase = tr.dataset.phase || '';
        if (phase === 'sending') {
            kind.textContent = t('batch_sending', 'Sending…');
            return;
        }
        if (phase === 'waiting') {
            kind.textContent = t('batch_waiting', 'Waiting for a connection.');
            return;
        }
        if (phase === 'miss') {
            kind.textContent = t('batch_not_arrived', 'Did not arrive.');
            return;
        }
        if (phase === 'cancelled') {
            kind.textContent = t('batch_cancel_done', 'Reading cancelled.');
        }
    }

    function holdPile(li) {
        if (!li) return;
        const server = li.querySelector(
            'tr[data-read="queued"], tr[data-read="running"]',
        );
        const live = !!(server || localStill(li));
        if (live) {
            li.dataset.reading = '1';
            paintBatchTitle(li, true);
            if (li.dataset.batch && !batchWatch[li.dataset.batch]) {
                watchBatch(li.dataset.batch, li);
            }
        } else {
            paintBatchTitle(li, false);
            delete li.dataset.reading;
        }
        stampLiveBatches();
    }

    function cancelShot(li, tr) {
        const shot = tr && tr._shot;
        if (shot) {
            shot.cancelled = true;
            if (shot.ctrl) {
                try { shot.ctrl.abort(); } catch (e) { /* already ended */ }
            }
        }
        if (tr) {
            tr.dataset.phase = 'cancelled';
            paintShotPhase(tr);
        }
        if (tr && tr.dataset.line) cancelLineRead(li, tr);
        else holdPile(li);
    }

    function shellApp() {
        try {
            return window.AndroidApp || AndroidApp;
        } catch (e) {
            return null;
        }
    }

    /** The shell keeps the bytes. Pocketing the phone must not lose the photo. */
    function shellKeepShot(shot) {
        const app = shellApp();
        if (!app || typeof app.keepShot !== 'function' || !shot || !shot.attempt) return;
        const place = shot.place || {};
        try {
            app.keepShot(
                shot.attempt,
                shot.url || '',
                place.lat != null ? String(place.lat) : '',
                place.lng != null ? String(place.lng) : '',
                currentSessionId(),
            );
        } catch (e) { /* the row still waits on this page */ }
    }

    function shellDropShot(attempt) {
        const app = shellApp();
        if (!app || typeof app.dropShot !== 'function' || !attempt) return;
        try { app.dropShot(attempt); } catch (e) { /* already gone */ }
    }

    function giveUpShot(li, tr, url, place, tries, rejected) {
        if (!rejected && (tries || 0) < 1) {
            sendShot(li, tr, url, place, (tries || 0) + 1);
            return;
        }
        if (!rejected) {
            tr.dataset.phase = 'waiting';
            paintShotPhase(tr);
            if (tr._shot) shellKeepShot(tr._shot);
            holdPile(li);
            return;
        }
        tr.dataset.phase = 'miss';
        paintShotPhase(tr);
        holdPile(li);
    }

    /** Open the card on the server. Empty when the network does not answer. */
    function ensurePile(li) {
        if (!li) return Promise.resolve('');
        if (li.dataset.batch) return Promise.resolve(li.dataset.batch);
        if (li._opening) return li._opening;
        if (!li.dataset.capture) return Promise.resolve('');
        let ctrl = null;
        if (typeof AbortController !== 'undefined') ctrl = new AbortController();
        const timer = window.setTimeout(function () {
            if (!ctrl) return;
            try { ctrl.abort(); } catch (e) { /* already ended */ }
        }, SEND_MS);
        li._opening = postJson('/secretary/batch', {
            session_id: localStorage.getItem(SID) || null,
            kind: li.dataset.capture,
        }, ctrl ? ctrl.signal : undefined).then(function (opened) {
            window.clearTimeout(timer);
            li._opening = null;
            if (!opened || opened.status !== 'ok' || !opened.batch_id) {
                li._openReject = !!(opened && opened.error && opened.error !== 'offline');
                return '';
            }
            li._openReject = false;
            li.dataset.batch = String(opened.batch_id);
            if (opened.session_id) {
                try { localStorage.setItem(SID, String(opened.session_id)); } catch (e) { /* ignore */ }
            }
            watchBatch(li.dataset.batch, li);
            return li.dataset.batch;
        }).catch(function () {
            window.clearTimeout(timer);
            li._opening = null;
            li._openReject = false;
            return '';
        });
        return li._opening;
    }

    /** One photo. The clock cuts a dead line. The same attempt is not a new row. */
    function sendShot(li, tr, url, place, tries) {
        if (!li || !tr || !url) return;
        tries = tries || 0;
        if (!tr._shot) {
            tr._shot = {
                attempt: newAttempt(),
                url: url,
                place: place,
                ctrl: null,
                cancelled: false,
            };
            tr.dataset.attempt = tr._shot.attempt;
        } else {
            tr._shot.url = url;
            tr._shot.place = place;
            tr._shot.cancelled = false;
        }
        const shot = tr._shot;
        tr.dataset.phase = 'sending';
        delete tr.dataset.ready;
        const preview = tr.querySelector('img');
        if (preview && url && !preview.getAttribute('src')) preview.src = url;
        paintShotPhase(tr);
        armPileRead(li);
        stampLiveBatches();
        shellKeepShot(shot);
        if (li.dataset.batch && !batchWatch[li.dataset.batch]) {
            watchBatch(li.dataset.batch, li);
        }
        ensurePile(li).then(function (batchId) {
            if (shot.cancelled) return;
            if (!batchId) {
                giveUpShot(li, tr, url, place, tries, !!li._openReject);
                return;
            }
            postShot(li, tr, shot, url, place, tries);
        });
    }

    function postShot(li, tr, shot, url, place, tries) {
        let ctrl = null;
        if (typeof AbortController !== 'undefined') ctrl = new AbortController();
        shot.ctrl = ctrl;
        const timer = window.setTimeout(function () {
            if (!ctrl) return;
            try { ctrl.abort(); } catch (e) { /* already ended */ }
        }, SEND_MS);
        postJson('/secretary/batch/add', {
            batch_id: li.dataset.batch,
            image: url,
            attempt: shot.attempt,
            lat: place && place.lat,
            lng: place && place.lng,
        }, ctrl ? ctrl.signal : undefined).then(function (added) {
            window.clearTimeout(timer);
            if (shot.cancelled) {
                if (added && added.line && added.line.id) {
                    tr.dataset.line = String(added.line.id);
                    cancelLineRead(li, tr);
                }
                return;
            }
            if (!(added && added.line)) {
                const rejected = !!(added && added.error && added.error !== 'offline');
                giveUpShot(li, tr, url, place, tries, rejected);
                return;
            }
            paintBatchLine(tr, added.line);
            keepScreen(url, added.line);
            // A photo that lands after a send is a new billable. The check
            // on Odoo is the old pile; this one has not gone yet.
            markPileDirty(li);
            // Now queued on the server. Leaving before the next look must
            // still leave the pile for the shell to watch.
            stampLiveBatches();
            shellDropShot(shot.attempt);
            if (!li.dataset.captured) {
                li.dataset.captured = '1';
                captureCue();
            }
            if (!(place && place.lat != null)) {
                pinWhenKnown(li.dataset.batch, added.line.id);
            }
            if (li.dataset.reading === '1') watchBatch(li.dataset.batch, li);
        }).catch(function () {
            window.clearTimeout(timer);
            if (shot.cancelled) return;
            giveUpShot(li, tr, url, place, tries, false);
        });
    }

    /** Rows still holding a photo, once a link is back. Same attempt. */
    function resendWaiting() {
        if (phoneDown()) return;
        document.querySelectorAll('tr.batch-line').forEach(function (tr) {
            if (tr.dataset.phase !== 'waiting' || !tr._shot || !tr._shot.url) return;
            const li = tr.closest ? tr.closest('.batch-card') : null;
            if (!li) return;
            sendShot(li, tr, tr._shot.url, tr._shot.place, 0);
        });
    }

    async function addBatchPhotos(batchId, files) {
        if (!batchId || !files.length) return;
        const li = document.querySelector(
            '.batch-card[data-batch="' + batchId + '"]',
        );
        if (!li) return;
        const rows = [];
        const table = li.querySelector('table');
        for (let i = 0; i < files.length; i += 1) {
            const tr = batchRow(captureCard(li.dataset.capture));
            if (table) batchBody(table).appendChild(tr);
            tr.dataset.phase = 'sending';
            paintShotPhase(tr);
            const slots = li._batchSlots || [];
            slots.push(tr);
            li._batchSlots = slots;
            rows.push(tr);
        }
        armPileRead(li);
        watchBatch(batchId, li);
        const place = await placeNow();
        for (let i = 0; i < files.length; i += 1) {
            const url = await shrinkPhoto(files[i]);
            if (!url) {
                rows[i].dataset.phase = 'miss';
                paintShotPhase(rows[i]);
                holdPile(li);
                continue;
            }
            sendShot(li, rows[i], url, place, 0);
        }
    }

    async function startBatch(files, code) {
        if (!apiKey()) {
            els.keyStatus.textContent = t('need_key', 'Paste an API key or a temporary PIN first.');
            openDrawer();
            return;
        }
        // PIN is only for the door. /batch hashes the carnet; a PIN here
        // fails quietly and looks like the first shot after a user switch
        // was ignored.
        if (doorBusy || typedPin(apiKey())) {
            if (els.keyStatus) {
                els.keyStatus.textContent = t('confirming', 'Confirming…');
            }
            showKey();
            return;
        }
        // The card is on screen before the server answers. Airplane mode
        // still leaves the photos here, as not sent.
        const card = paintBatch('', files.length, code);
        const slots = card._batchSlots || [];
        slots.forEach(function (tr) {
            tr.dataset.phase = 'sending';
            paintShotPhase(tr);
        });
        if (files.length) {
            card.dataset.reading = '1';
            paintBatchTitle(card, true);
        }
        const placePromise = placeNow();
        const queued = [];
        for (let i = 0; i < files.length; i += 1) {
            const tr = slots[i];
            const url = await shrinkPhoto(files[i]);
            if (!url) {
                if (tr) {
                    tr.dataset.phase = 'miss';
                    paintShotPhase(tr);
                    holdPile(card);
                }
                continue;
            }
            if (tr) {
                const preview = tr.querySelector('img');
                if (preview) preview.src = url;
                queued.push({ tr: tr, url: url });
            }
        }
        placePromise.then(function (place) {
            queued.forEach(function (item) {
                sendShot(card, item.tr, item.url, place, 0);
            });
        });
    }

    function shrinkPhoto(file) {
        return new Promise(function (resolve) {
            const reader = new FileReader();
            reader.onload = function () {
                const url = onlyText(reader.result);
                const img = new Image();
                img.onload = function () {
                    // A date digit is a few pixels. Cutting and recompressing
                    // the photo turned a 6 into a 4. One that already fits
                    // goes as the camera left it.
                    const max = 4096;
                    let w = img.width;
                    let h = img.height;
                    if (w <= max && h <= max) {
                        resolve(url);
                        return;
                    }
                    const scale = max / Math.max(w, h);
                    w = Math.round(w * scale);
                    h = Math.round(h * scale);
                    const canvas = document.createElement('canvas');
                    canvas.width = w;
                    canvas.height = h;
                    const pen = canvas.getContext('2d');
                    if (!pen) {
                        resolve(url);
                        return;
                    }
                    pen.drawImage(img, 0, 0, w, h);
                    resolve(canvas.toDataURL('image/jpeg', 0.92));
                };
                img.onerror = function () { resolve(url); };
                img.src = url;
            };
            reader.onerror = function () { resolve(''); };
            reader.readAsDataURL(file);
        });
    }

    function showCachedCalendar() {
        const cal = readPocket().calendar;
        if (!cal) return false;
        if (cal.html) paintListResult(cal.html, { key: cal.key || '' });
        else addBubble('assistant', cal.empty || t(
            'cal_empty', 'Nothing on the calendar in the next 30 days.',
        ));
        return true;
    }

    function openCalendar() {
        if (cardWaiting()) return;
        if (phoneDown() || linkDown) {
            if (!showCachedCalendar()) sayOffline();
            return;
        }
        postJson('/secretary/calendar', {}).then(function (data) {
            if (!data || data.status !== 'ok') {
                if (!showCachedCalendar()) sayOffline();
                return;
            }
            if (data.session_id) {
                try { localStorage.setItem(SID, String(data.session_id)); } catch (e) { /* ignore */ }
            }
            rememberCalendar(data);
            if (data.html) paintListResult(data.html, { key: '' });
            else addBubble('assistant', data.empty || t(
                'cal_empty', 'Nothing on the calendar in the next 30 days.',
            ));
        }).catch(function () {
            if (!showCachedCalendar()) sayOffline();
        });
    }

    let lastPlace = null;
    let placeWaiters = [];

    function keepPlace(pos) {
        if (!pos || !pos.coords) return;
        lastPlace = {
            lat: pos.coords.latitude,
            lng: pos.coords.longitude,
        };
        const pending = placeWaiters.splice(0, placeWaiters.length);
        pending.forEach(function (fn) {
            try { fn(lastPlace); } catch (e) { /* the pin can wait */ }
        });
    }

    function placeNow() {
        return new Promise(function (resolve) {
            if (!navigator.geolocation) {
                resolve(lastPlace);
                return;
            }
            let done = false;
            const finish = function () {
                if (done) return;
                done = true;
                resolve(lastPlace);
            };
            navigator.geolocation.getCurrentPosition(
                function (pos) {
                    keepPlace(pos);
                    finish();
                },
                function () { finish(); },
                { enableHighAccuracy: true, timeout: 8000, maximumAge: 120000 },
            );
            window.setTimeout(finish, 8500);
        });
    }

    function pinWhenKnown(batchId, lineId) {
        if (!batchId || !lineId) return;
        const send = function (place) {
            if (!place) return;
            const li = document.querySelector(
                '.batch-card[data-batch="' + batchId + '"]',
            );
            const tr = li && li.querySelector('tr[data-line="' + lineId + '"]');
            if (tr && (rowLocked(tr) || tr.dataset.place)) return;
            postJson('/secretary/batch/place', {
                batch_id: batchId,
                line_id: lineId,
                lat: place.lat,
                lng: place.lng,
            }).then(function (data) {
                if (!data || data.status !== 'ok' || !li) return;
                applyBatch(li, data);
                markPileDirty(li);
            }).catch(function () { /* the photo stays */ });
        };
        if (lastPlace) {
            send(lastPlace);
            return;
        }
        placeWaiters.push(send);
    }

    function openHere() {
        if (scriptBlocked()) return;
        const maps = 'https://www.google.com/maps/search/?api=1&query=';
        if (!navigator.geolocation) {
            window.open(maps, '_blank', 'noopener');
            return;
        }
        navigator.geolocation.getCurrentPosition(function (pos) {
            const q = pos.coords.latitude + ',' + pos.coords.longitude;
            window.open(maps + encodeURIComponent(q), '_blank', 'noopener');
        }, function () {
            window.open(maps, '_blank', 'noopener');
        }, { enableHighAccuracy: true, timeout: 8000 });
    }

    function clearFabItems(nodes) {
        nodes.forEach(function (el) {
            if (el.parentNode) el.parentNode.removeChild(el);
        });
    }

    function cancelFabJobDrop() {
        fabJobEpoch += 1;
    }

    /**
     * The three of a kind slide shut onto their parent. Take them out of
     * the layer when that slide ends. Closing the round button hides the
     * layer at once, so those nodes go in the same turn.
     */
    function dropFabJobsSoon() {
        const menuOpen = els.fab && els.fab.classList.contains('is-open');
        if (!menuOpen) {
            cancelFabJobDrop();
            fillFabJobs();
            fabJobPivot = null;
            return;
        }
        const epoch = ++fabJobEpoch;
        const jobs = fabJobEls.slice();
        function finish() {
            if (epoch !== fabJobEpoch) return;
            fillFabJobs();
            fabJobPivot = null;
        }
        let pending = 0;
        jobs.forEach(function (el) {
            const prop = shutMotion(el);
            if (!prop) return;
            pending += 1;
            function onEnd(ev) {
                if (ev.target !== el || ev.propertyName !== prop) return;
                el.removeEventListener('transitionend', onEnd);
                pending -= 1;
                if (pending <= 0) finish();
            }
            el.addEventListener('transitionend', onEnd);
        });
        if (!pending) finish();
    }

    function shutMotion(el) {
        if (!el || !el.isConnected) return '';
        const style = window.getComputedStyle(el);
        const props = (style.transitionProperty || '').split(',');
        const durs = (style.transitionDuration || '').split(',');
        let opacity = '';
        for (let i = 0; i < props.length; i += 1) {
            const name = props[i].trim();
            if (!(parseFloat(durs[i] || '0') > 0)) continue;
            if (name === 'transform' || name === 'all') return 'transform';
            if (name === 'opacity') opacity = 'opacity';
        }
        return opacity;
    }

    function fillFabJobs() {
        const menu = document.getElementById('fab-menu');
        clearFabItems(fabJobEls);
        fabJobEls = [];
        fabJobsFresh = false;
        if (!menu || fabSel == null || !fabShown[fabSel]) return;
        fabJobs(fabShown[fabSel]).forEach(function (job) {
            const item = document.createElement('button');
            item.type = 'button';
            item.className = 'fab-item fab-job';
            const mark = document.createElement('span');
            mark.className = 'fab-plus';
            mark.setAttribute('aria-hidden', 'true');
            mark.innerHTML = job.icon;
            item.appendChild(mark);
            const word = document.createElement('span');
            word.textContent = job.word;
            item.appendChild(word);
            on(item, 'click', function (ev) {
                ev.stopPropagation();
                setFabOpen(false);
                job.go();
            });
            item.dataset.open = 'false';
            menu.appendChild(item);
            fabJobEls.push(item);
        });
        fabJobsFresh = fabJobEls.length > 0;
    }

    function fabZone(fab) {
        const bar = document.querySelector('header.top');
        const dock = document.getElementById('dock');
        const barBottom = bar ? bar.getBoundingClientRect().bottom : 8;
        const dockTop = dock ? dock.getBoundingClientRect().top : window.innerHeight;
        return {
            xMin: 16,
            xMax: window.innerWidth - 8,
            yMin: barBottom + 8,
            yMax: dockTop - 8,
            tx: fab.cx,
            ty: fab.cy,
            R: window.innerWidth,
        };
    }

    function layoutFab() {
        const Fab = window.FabMenuLayout;
        if (!Fab || !els.fab || !els.fabMain) return;
        const open = els.fab.classList.contains('is-open');
        const box = els.fabMain.getBoundingClientRect();
        const fab = {
            cx: box.left + box.width / 2,
            cy: box.top + box.height / 2,
            r: box.width / 2,
        };
        const kindLs = Fab.measure(fabShown.map(function (kind) {
            return kind.label;
        }), { font: '600 16px "Segoe UI", system-ui, sans-serif' });
        const jobs = fabSel != null && fabShown[fabSel]
            ? fabJobs(fabShown[fabSel]) : [];
        const jobLs = Fab.measure(jobs.map(function (job) {
            return job.word;
        }), { icon: true, font: '600 16px "Segoe UI", system-ui, sans-serif' });
        const solved = Fab.solveMenu({
            layout: fabLayout === 'flat' ? 'list' : 'fan',
            fab: fab,
            sel: open ? fabSel : null,
            Z: fabZone(fab),
            kindLs: kindLs,
            jobLs: jobLs,
        });
        if (solved.L2 && solved.L2.ok === false) {
            console.warn('secretary fab overflow', solved.L2.v);
        }
        if (solved.L3 && solved.L3.ok === false) {
            console.warn('secretary fab overflow', solved.L3.v);
        }
        const P2 = solved.P2;
        const P3 = solved.P3;
        const jobPivot = (P3 || fabJobPivot || P2);
        if (P3) {
            fabJobPivot = { x: P3.x, y: P3.y };
        }
        fabKindEls.forEach(function (el, i) {
            const rect = (solved.L2 && solved.L2.rects)
                ? solved.L2.rects[i]
                : { cx: P2.x, cy: P2.y, w: 100, h: 44, a: 0 };
            const shown = open && (fabSel == null || fabSel === i);
            Fab.applyItem(el, rect, shown, P2, i);
            el.setAttribute('aria-expanded', shown && fabSel === i ? 'true' : 'false');
            el.setAttribute('tabindex', shown ? '0' : '-1');
            if (shown) el.removeAttribute('aria-hidden');
            else el.setAttribute('aria-hidden', 'true');
        });
        const jobsShown = !!(solved.L3 && open);
        function jobRect(i) {
            return (solved.L3 && solved.L3.rects)
                ? solved.L3.rects[i]
                : { cx: jobPivot.x, cy: jobPivot.y, w: 100, h: 44, a: 0 };
        }
        if (fabJobsFresh && jobsShown) {
            // No transition on the first paint: --x starts unset, so the
            // pill sits at 0,0 (the top of the layer) and would fly from
            // the sky. Park it on the mother first, then let it open.
            fabJobEls.forEach(function (el, i) {
                el.style.transition = 'none';
                Fab.applyItem(el, jobRect(i), false, jobPivot, i);
            });
            fabJobEls.forEach(function (el) { void el.offsetWidth; });
            fabJobEls.forEach(function (el) { el.style.transition = ''; });
            fabJobsFresh = false;
        }
        fabJobEls.forEach(function (el, i) {
            const rect = jobRect(i);
            Fab.applyItem(el, rect, jobsShown, jobPivot, i);
            el.setAttribute('tabindex', jobsShown ? '0' : '-1');
            if (jobsShown) el.removeAttribute('aria-hidden');
            else el.setAttribute('aria-hidden', 'true');
        });
    }

    function watchFabLayout() {
        if (fabWatching) return;
        fabWatching = true;
        window.addEventListener('resize', layoutFab);
        window.addEventListener('orientationchange', layoutFab);
        if (window.visualViewport) {
            window.visualViewport.addEventListener('resize', layoutFab);
        }
        if (document.fonts && document.fonts.ready) {
            document.fonts.ready.then(layoutFab);
        }
    }

    /** What the script is doing right now, in its own words. */
    function draftSays(key, fallback) {
        const card = draft || listDraft;
        if (!card) return;
        card.note = key ? t(key, fallback) : '';
        card.busy = !!key;
        if (card === listDraft) paintListFilter();
        else paintDraft();
        paintTalk();
    }

    let warnTimer = 0;

    function cancelWarnSpeech() {
        if (!warnTimer) return;
        clearTimeout(warnTimer);
        warnTimer = 0;
    }

    function warnDelayMs() {
        const n = branding && branding.warn_delay_seconds;
        if (n === 0 || n === '0') return 0;
        const parsed = parseInt(n, 10);
        if (!isFinite(parsed) || parsed < 0) return 10000;
        return parsed * 1000;
    }

    /**
     * The card already shows the sentence. The voice waits, and gives up
     * if you start talking again or the sentence on the card changes.
     */
    function warnLater(card, says) {
        cancelWarnSpeech();
        if (!card || !says) return;
        const wait = warnDelayMs();
        const fire = function () {
            warnTimer = 0;
            const current = draft || listDraft;
            if (current !== card || card.note !== says) return;
            tellPocket(says);
            resultCue().then(function () { speak(says); });
        };
        if (wait <= 0) fire();
        else warnTimer = setTimeout(fire, wait);
    }

    /**
     * The ball is back in your court, said out loud and not only written.
     *
     * This is dictated walking, with the phone in a pocket or face down on
     * a bonnet —that is what a walkie is—, so a card that prints «Still to
     * say: Cliente» and then says nothing is a wait with no end to it: you
     * find out at the bottom of a long dictation that it had been sitting
     * there the whole time. The speaker switch still rules it; muted, the
     * card is all there is, which is the deal that switch makes.
     */
    function draftTells(text) {
        cancelWarnSpeech();
        const card = draft || listDraft;
        if (!card) return;
        card.note = onlyText(text) || '';
        card.busy = false;
        if (card === listDraft) paintListFilter();
        else paintDraft();
        paintTalk();
        if (!card.note) return;
        const say = card.note;
        // In front, the ready cue and the voice. Away, the same words
        // as a notification: the shell drops it when you are looking.
        tellPocket(say);
        resultCue().then(function () { speak(say); });
    }

    /**
     * Waiting on you, and saying what for. A card with nothing written on
     * it reads as one that died, whatever the list above it says.
     */
    function draftWaits() {
        if (!draft) return;
        draft.busy = false;
        const owed = draft.missing.map(function (name) {
            const field = (draft.script.fields || []).find(function (f) {
                return f.name === name;
            });
            return (field && field.label) || name;
        });
        let says = '';
        if (owed.length === 1) {
            says = t('draft_owed', 'Still to say: %s').replace('%s', owed[0]);
        } else if (owed.length) {
            says = t(
                'draft_owed_more',
                'Some fields are still needed to finish.',
            );
        }
        const card = draft;
        card.note = says;
        paintDraft();
        paintTalk();
        warnLater(card, says);
    }

    /** Why it stopped, in the server's own words. Never in silence. */
    function draftStopped(text) {
        if (!draft && !listDraft) return;
        draftTells(onlyText(text) || t(
            'draft_failed', 'It could not be created. Try again.',
        ));
    }

    /**
     * Change starts on the same filter a list uses. Accept searches;
     * tapping one row and Accept again opens it. Listing is the other
     * job: every match, with a link on the code.
     */
    async function findDraft(kind) {
        if (draft) closeDraft();
        await openList(kind, { pick: true });
    }

    async function findSay(said) {
        if (!draft) return;
        if (draft.readonly || phoneDown() || linkDown) {
            sayOffline();
            return;
        }
        draftSays('draft_looking', 'Looking for it…');
        let data = null;
        try {
            data = await postJson('/secretary/draft/find', {
                key: draft.key, said: said,
            });
        } catch (e) { /* nothing found is said below */ }
        // Looking up a record is answered here or not at all: there is no
        // card over there yet for the shell to speak for.
        markTurnClosed();
        if (!draft) return;
        const rows = (data && data.rows) || [];
        if (!rows.length) {
            draftStopped(t('draft_nofind', 'Nothing came up. Say it another way.'));
            return;
        }
        if (rows.length === 1) {
            openDraft(draft.key, rows[0].id);
            return;
        }
        draft.choices = [{
            field: '__record__',
            label: draft.label,
            said: said,
            rows: rows,
            more: !!(data && data.more),
        }];
        // A list nobody is looking at is a card that said nothing again.
        draftTells(t('draft_which', 'Which one? Say who it is for.'));
    }

    async function openDraft(key, recordId) {
        if (scriptBlocked()) return;
        let data = null;
        try {
            data = await postJson('/secretary/draft/script', {
                key: key, record_id: recordId || null,
            });
        } catch (e) {
            sayOffline();
            return;
        }
        if (!data || data.status !== 'ok') {
            if (data && data.error === 'offline') sayOffline();
            return;
        }
        if (data.left) {
            const card = document.getElementById('draft-card');
            if (card) card.remove();
            paintTrace(data.left, true);
        }
        showDraft(data);
    }

    /**
     * The list is a card over there too. Nothing of a record is written,
     * but the filter has to survive the pocket: the shell watches the
     * same row an add uses, and coming back reads it instead of the
     * sentence that died in the air.
     */
    function showList(data) {
        if (!data || !data.script) return;
        markDraftOpen();
        stampDraft(data.at);
        const fresh = {
            listing: true,
            picking: !!(data.picking || (data.values || {}).__picking__),
            matches: [],
            picked: 0,
            searched: false,
            id: data.draft_id || 0,
            key: data.key,
            ask: data.ask || '',
            script: data.script,
            record: null,
            values: data.values || {},
            labels: data.labels || {},
            choices: data.choices || [],
            missing: [],
            busy: false,
            note: data.note || '',
            touched: !!data.touched,
            waiting: !!data.waiting,
            sent: false,
            card: 0,
        };
        if (listDraft && draftMark(listDraft) === draftMark(fresh)) return;
        listDraft = fresh;
        paintTalk();
        listTells();
        if (data.note) tellPocket(data.note);
        // The filter is the only card talk writes on. Once it is complete
        // the search is the next step, and forgetting Accept looked like
        // nothing had happened. Edit keeps Accept: that button is the cut
        // between the filter and the record card.
    }

    function listTells() {
        if (!listDraft) return;
        listDraft.busy = false;
        listDraft.note = '';
        paintListFilter();
        paintTalk();
    }

    async function openList(kind, opts) {
        if (scriptBlocked()) return;
        const pick = !!(opts && opts.pick);
        if (draft) closeDraft();
        if (listDraft) parkList();
        let data = null;
        try {
            data = await postJson('/secretary/list/open', {
                key: kind.key, pick: pick,
            });
        } catch (e) {
            sayOffline();
            return;
        }
        if (!data || data.status !== 'ok') {
            if (data && data.error === 'offline') sayOffline();
            return;
        }
        showList(data);
        // Defaults already fill a list. The search is a read, so the
        // table comes with the card. Edit still waits for Accept.
        if (!pick && data.waiting && !(data.choices || []).length) {
            listRun();
        }
    }

    async function listSay(said, chose) {
        if (!listDraft) return;
        if (listDraft.readonly || phoneDown() || linkDown) {
            sayOffline();
            return;
        }
        const key = listDraft.key;
        const id = listDraft.id;
        const keptTable = listDraft.tableId || '';
        draftSays('draft_placing', 'Placing what you said…');
        let data = null;
        try {
            data = await postJson('/secretary/list/say', {
                key: key,
                draft_id: id,
                said: said || '',
                chose: chose || null,
            });
        } catch (e) {
            return;
        }
        markTurnClosed();
        if (!listDraft || listDraft.key !== key) return;
        if (!data || data.status !== 'ok') {
            draftStopped(data && data.error);
            return;
        }
        if (!(data.heard || []).length) {
            draftStopped(t(
                'draft_unplaced',
                'I could not place that. Say it another way.',
            ));
            return;
        }
        stampDraft(data.at);
        showList(data);
        if (listDraft && keptTable) {
            listDraft.tableId = keptTable;
            paintListFilter();
        }
        // Coming back paints the table from the thread. Searching again
        // here is the sentence that just landed, not that look.
        if (!data.picking && data.touched && data.waiting
                && !(data.choices || []).length) {
            listRun();
        }
    }

    /**
     * One listing: the form, then the rows. A new search replaces the
     * rows. It does not open a second card.
     */
    function paintListResult(html, data) {
        if (!els.log || !html) return;
        const tid = onlyText((data && data.table_id) || (data && data.id) || '');
        const live = document.getElementById('list-filter');
        let li = null;
        if (live && (!tid || !live.dataset.table || live.dataset.table === tid)) {
            li = live;
        }
        if (!li && tid) {
            li = document.querySelector('.list-kept[data-table="' + tid + '"]');
        }
        if (!li) {
            li = document.createElement('li');
            li.className = 'assistant list-kept';
            els.log.appendChild(li);
        }
        li.classList.add('list-kept');
        if (tid) li.dataset.table = tid;
        const key = (data && data.key) || (listDraft && listDraft.key) || '';
        if (key) li.dataset.key = key;
        const query = data && data.query;
        if (query && query.lines) li._query = query;
        if (li.id !== 'list-filter' && query && query.lines
                && !li.querySelector('.draft-fields')) {
            paintSnapshotFields(li, query);
        }
        paintListQuery(li, query, key);
        let body = li.querySelector('.list-body');
        if (!body) {
            body = document.createElement('div');
            body.className = 'list-body';
            li.appendChild(body);
        }
        body.innerHTML = '';
        paintHtml(body, html);
        armListEdit(body, key);
        foldListTable(li, data);
        const extra = overLimitNote(data);
        const oldNote = li.querySelector('.draft-note');
        if (oldNote) oldNote.remove();
        if (extra) {
            const note = document.createElement('p');
            note.className = 'draft-note';
            note.textContent = extra;
            li.appendChild(note);
        }
        stampCard(li);
        scrollThread();
        return li;
    }

    function paintSnapshotFields(li, query) {
        const head = document.createElement('h3');
        head.className = 'draft-head';
        head.textContent = query.ask || '';
        li.insertBefore(head, li.firstChild);
        const list = document.createElement('ul');
        list.className = 'draft-fields';
        (query.lines || []).forEach(function (line) {
            const row = document.createElement('li');
            row.className = 'draft-field' + (line.value ? ' is-done' : '');
            const name = document.createElement('span');
            name.className = 'draft-name';
            name.textContent = line.label || '';
            const value = document.createElement('span');
            value.className = 'draft-value';
            value.textContent = line.value || '';
            const tail = document.createElement('span');
            tail.className = 'draft-tail';
            tail.appendChild(value);
            row.appendChild(name);
            row.appendChild(tail);
            list.appendChild(row);
        });
        const tools = li.querySelector('.list-query');
        if (tools) li.insertBefore(list, tools);
        else li.appendChild(list);
    }

    /** Share and the loupe, on the same card as the form. No second title. */
    function paintListQuery(li, query, key) {
        if (!li || li.querySelector('.list-query')) return;
        const box = document.createElement('div');
        box.className = 'list-query';
        const tools = document.createElement('div');
        tools.className = 'list-query-tools';
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'list-refine';
        btn.setAttribute('aria-label', t('list_refine', 'Refine this search'));
        btn.innerHTML = LOUPE;
        btn.disabled = handsHeld();
        on(btn, 'click', function (ev) {
            ev.preventDefault();
            ev.stopPropagation();
            if (handsHeld()) return;
            wakeList(li);
        });
        tools.appendChild(shareButton(li));
        tools.appendChild(btn);
        box.appendChild(tools);
        const body = li.querySelector('.list-body');
        if (body) li.insertBefore(box, body);
        else li.appendChild(box);
    }

    /**
     * The loupe. This table's filter starts listening again.
     * The rows stay until the next sentence replaces them.
     */
    async function wakeList(li) {
        if (handsHeld() || !li) return;
        const query = li._query;
        const key = li.dataset.key;
        const kind = draftKinds.find(function (row) {
            return row.key === key;
        });
        if (!kind || !query) return;
        if (draft) closeDraft();
        let data = null;
        try {
            data = await postJson('/secretary/list/open', {
                key: kind.key,
                values: query.values || {},
                labels: query.labels || {},
            });
        } catch (e) {
            return;
        }
        if (!data || data.status !== 'ok') return;
        showList(data);
        if (!listDraft) return;
        listDraft.tableId = li.dataset.table || '';
        const born = document.getElementById('list-filter');
        if (born && born !== li) born.remove();
        paintListFilter();
    }

    /**
     * The pencil on the first cell. The code stays the link to Odoo.
     * The rest of the row is not a button.
     */
    function armListEdit(box, key) {
        key = key || (listDraft && listDraft.key);
        if (!key || !kindCanEdit(key)) return;
        box.querySelectorAll('tbody tr[data-id]').forEach(function (row) {
            const id = Number(row.getAttribute('data-id'));
            const cell = row.querySelector('td');
            if (!(id > 0) || !cell || cell.querySelector('.edit-pencil')) return;
            const btn = editPencil(function () {
                spotRow(row);
                openRecordForEdit(key, id);
            }, true);
            cell.appendChild(btn);
            const link = cell.querySelector('a.open-odoo');
            if (link) {
                on(link, 'click', function () { spotRow(row); });
            }
            on(row, 'click', function (ev) {
                if (ev.target.closest('a, .edit-pencil')) return;
                spotRow(row, true);
            });
        });
    }

    /**
     * The row you just opened, so you can find it again. One at a time.
     * A plain cell toggles it. The link and the pencil only ever set it.
     */
    function spotRow(row, toggle) {
        if (!row) return;
        const on = row.classList.contains('is-spot');
        const all = document.querySelectorAll('.log tr.is-spot');
        for (let i = 0; i < all.length; i += 1) all[i].classList.remove('is-spot');
        if (toggle && on) return;
        row.classList.add('is-spot');
    }

    /**
     * The pencil on a card already in the thread, of a create or an edit
     * that finished. The live card is not this. The text of the card is
     * not the button.
     */
    function armTraceEdit(li, record) {
        const key = onlyText(record && record.key).trim();
        const id = Number(record && record.id);
        if (!key || !(id > 0) || !kindCanEdit(key)) return;
        if (li.querySelector('.edit-pencil')) return;
        const btn = editPencil(function () {
            openRecordForEdit(key, id);
        });
        const head = li.querySelector('.trace-line');
        if (head) head.appendChild(btn);
        else li.appendChild(btn);
    }

    function shareButton(root) {
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'share-bit';
        btn.setAttribute('aria-label', t('share', 'Share'));
        btn.innerHTML = SHARE;
        on(btn, 'click', function (ev) {
            ev.preventDefault();
            ev.stopPropagation();
            openShareMenu(btn, root);
        });
        return btn;
    }

    function closeShareMenu() {
        const menu = document.querySelector('.share-menu');
        const veil = document.querySelector('.share-veil');
        if (menu) menu.remove();
        if (veil) veil.remove();
        if (menu && !closingFromPop) leaveLayer('share');
    }

    function shareMenuItem(kind, label, ready, root) {
        const item = document.createElement('button');
        item.type = 'button';
        item.className = 'share-menu-item';
        item.textContent = label;
        item.onclick = function () {
            closeShareMenu();
            if (kind === 'pdf') {
                sharePdf(root);
                return;
            }
            const text = ready[kind];
            if (!text) return;
            try {
                const bridge = window.AndroidShare || AndroidShare;
                bridge.share(text);
                return;
            } catch (e) { /* a browser: the sheet below */ }
            if (navigator.share) navigator.share({ text: text });
        };
        return item;
    }

    function fileBit(value) {
        const bit = onlyText(value)
            .normalize('NFD')
            .replace(/[\u0300-\u036f]/g, '')
            .replace(/[^A-Za-z0-9.]+/g, '');
        return bit.slice(0, 40) || 'nd';
    }

    function asciiBytes(text) {
        const out = new Uint8Array(text.length);
        for (let i = 0; i < text.length; i += 1) out[i] = text.charCodeAt(i) & 0xff;
        return out;
    }

    function concatBytes(parts) {
        let size = 0;
        parts.forEach(function (part) { size += part.length; });
        const out = new Uint8Array(size);
        let at = 0;
        parts.forEach(function (part) {
            out.set(part, at);
            at += part.length;
        });
        return out;
    }

    function wrapLine(pen, text, maxWidth) {
        const words = text.split(/\s+/).filter(Boolean);
        const out = [];
        let line = '';
        words.forEach(function (word) {
            const trial = line ? (line + ' ' + word) : word;
            if (line && pen.measureText(trial).width > maxWidth) {
                out.push(line);
                line = word;
            } else {
                line = trial;
            }
        });
        if (line) out.push(line);
        return out.length ? out : [''];
    }

    function pageJpeg(lines) {
        const canvas = document.createElement('canvas');
        canvas.width = 595;
        canvas.height = 842;
        const pen = canvas.getContext('2d');
        if (!pen) return null;
        pen.fillStyle = '#ffffff';
        pen.fillRect(0, 0, canvas.width, canvas.height);
        pen.fillStyle = '#111111';
        pen.font = '16px sans-serif';
        lines.forEach(function (line, index) {
            pen.fillText(line, 36, 48 + index * 22);
        });
        const raw = canvas.toDataURL('image/jpeg', 0.92).split(',')[1] || '';
        if (!raw) return null;
        const bin = atob(raw);
        const bytes = new Uint8Array(bin.length);
        for (let i = 0; i < bin.length; i += 1) bytes[i] = bin.charCodeAt(i);
        return bytes;
    }

    function pdfFromJpegs(images) {
        const chunks = [asciiBytes('%PDF-1.4\n')];
        const xref = [0];
        function add(bytes) {
            let at = 0;
            chunks.forEach(function (part) { at += part.length; });
            xref.push(at);
            chunks.push(bytes);
        }
        const kids = [];
        const objects = [];
        images.forEach(function (jpeg, index) {
            const contentId = 3 + index * 3;
            const pageId = contentId + 1;
            const imageId = contentId + 2;
            kids.push(pageId + ' 0 R');
            const draw = 'q\n595 0 0 842 0 0 cm\n/Im0 Do\nQ\n';
            objects.push(asciiBytes(
                contentId + ' 0 obj\n<< /Length ' + draw.length + ' >>\nstream\n'
                + draw + 'endstream\nendobj\n',
            ));
            objects.push(asciiBytes(
                pageId + ' 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] '
                + '/Contents ' + contentId + ' 0 R /Resources << /XObject << /Im0 '
                + imageId + ' 0 R >> >> >>\nendobj\n',
            ));
            objects.push(concatBytes([
                asciiBytes(
                    imageId + ' 0 obj\n<< /Type /XObject /Subtype /Image /Width 595 '
                    + '/Height 842 /ColorSpace /DeviceRGB /BitsPerComponent 8 '
                    + '/Filter /DCTDecode /Length ' + jpeg.length + ' >>\nstream\n',
                ),
                jpeg,
                asciiBytes('\nendstream\nendobj\n'),
            ]));
        });
        add(asciiBytes('1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n'));
        add(asciiBytes(
            '2 0 obj\n<< /Type /Pages /Kids [' + kids.join(' ') + '] /Count '
            + images.length + ' >>\nendobj\n',
        ));
        objects.forEach(add);
        let size = 0;
        chunks.forEach(function (part) { size += part.length; });
        let tail = 'xref\n0 ' + xref.length + '\n0000000000 65535 f \n';
        for (let i = 1; i < xref.length; i += 1) {
            tail += String(xref[i]).padStart(10, '0') + ' 00000 n \n';
        }
        tail += 'trailer << /Size ' + xref.length + ' /Root 1 0 R >>\nstartxref\n'
            + size + '\n%%EOF\n';
        return concatBytes(chunks.concat([asciiBytes(tail)]));
    }

    function crc32(bytes) {
        let crc = 0xffffffff;
        for (let i = 0; i < bytes.length; i += 1) {
            crc ^= bytes[i];
            for (let bit = 0; bit < 8; bit += 1) {
                crc = (crc >>> 1) ^ (crc & 1 ? 0xedb88320 : 0);
            }
        }
        return (crc ^ 0xffffffff) >>> 0;
    }

    function u16(n) {
        return asciiBytes(String.fromCharCode(n & 255, (n >> 8) & 255));
    }

    function u32(n) {
        return asciiBytes(String.fromCharCode(
            n & 255, (n >> 8) & 255, (n >> 16) & 255, (n >> 24) & 255,
        ));
    }

    function zipStore(files) {
        const locals = [];
        const central = [];
        let offset = 0;
        files.forEach(function (file) {
            const name = asciiBytes(file.name);
            const data = file.bytes;
            const crc = crc32(data);
            const local = concatBytes([
                u32(0x04034b50), u16(20), u16(0), u16(0), u16(0), u16(0),
                u32(crc), u32(data.length), u32(data.length),
                u16(name.length), u16(0), name, data,
            ]);
            const head = concatBytes([
                u32(0x02014b50), u16(20), u16(20), u16(0), u16(0),
                u16(0), u16(0), u32(crc), u32(data.length), u32(data.length),
                u16(name.length), u16(0), u16(0), u16(0), u16(0), u32(0),
                u32(offset), name,
            ]);
            locals.push(local);
            central.push(head);
            offset += local.length;
        });
        const dir = concatBytes(central);
        const end = concatBytes([
            u32(0x06054b50), u16(0), u16(0), u16(files.length), u16(files.length),
            u32(dir.length), u32(offset), u16(0),
        ]);
        return concatBytes(locals.concat([dir, end]));
    }

    function b64Bytes(bytes) {
        let out = '';
        const step = 0x8000;
        for (let i = 0; i < bytes.length; i += step) {
            const slice = bytes.subarray(i, i + step);
            out += String.fromCharCode.apply(null, slice);
        }
        return btoa(out);
    }

    function paintRowLock(tr) {
        const locked = rowLocked(tr);
        tr.classList.toggle('is-posted', locked);
        const handle = tr.querySelector('.batch-drag');
        if (handle && tr.dataset.drag === '1') {
            handle.hidden = false;
            handle.disabled = locked;
            handle.classList.toggle('is-locked', locked);
        }
        const mic = tr.querySelector('.batch-mic');
        if (mic) {
            mic.hidden = locked;
            mic.disabled = locked || !tr.dataset.line;
            if (locked) mic.classList.remove('is-on');
            mic.setAttribute('aria-label', t('batch_note', 'Voice note'));
        }
        const cam = tr.querySelector('.batch-reshoot');
        if (cam) {
            cam.hidden = locked;
            cam.classList.remove('is-lock');
            cam.innerHTML = CAMERA_ICON;
            cam.setAttribute('aria-label', (locked && cardSays(tr.closest('.batch-card'), 'locked'))
                || t('batch_reshoot', 'Take a new photo'));
        }
        const box = tr.querySelector('input[type="checkbox"]');
        if (box && locked) {
            box.checked = false;
            box.disabled = true;
        } else if (box) {
            box.disabled = false;
        }
    }

    async function refreshBilled(li) {
        let data = null;
        try {
            data = await postJson('/secretary/batch/status', {
                batch_id: li.dataset.batch,
            });
        } catch (e) {
            data = null;
        }
        if (!data || data.status !== 'ok') {
            askNoted(t('batch_send_failed', 'Could not send.'));
            return false;
        }
        (data.lines || []).forEach(function (line) {
            if (!line || line.id == null) return;
            const tr = li.querySelector('tr[data-line="' + line.id + '"]');
            if (!tr) return;
            tr.dataset.account = line.account || 'open';
            paintRowLock(tr);
        });
        paintOdooMark(li);
        return true;
    }

    /** The card goes whole: every row Odoo has not closed. Its kind picks what it takes. */
    function rowsToSend(li) {
        const ids = [];
        li.querySelectorAll('tr.batch-line').forEach(function (tr) {
            if (rowLocked(tr) || !tr.dataset.line) return;
            ids.push(tr.dataset.line);
        });
        return ids;
    }

    async function sendBatch(li) {
        if (!li || li.dataset.delivering === '1') return;
        // Odoo already accepted this card. A later reload rewrites the tax
        // id in the reading, so the text no longer matches the stored
        // signature, but that is not a new send.
        if (alreadySent(li)) {
            paintOdooMark(li);
            return;
        }
        li.dataset.delivering = '1';
        paintOdooMark(li);
        // The button locks until Odoo answers. The stop-talking cue is the
        // sign that the tap was taken; otherwise the wait looks like nothing.
        if (appInFront()) playCue('up');
        function release() {
            delete li.dataset.delivering;
            paintOdooMark(li);
        }
        const ok = await refreshBilled(li);
        if (!ok) {
            release();
            return;
        }
        if (li.dataset.deliverFailed === '1') {
            try {
                const fresh = await postJson('/secretary/batch/status', {
                    batch_id: li.dataset.batch,
                });
                if (fresh && fresh.status === 'ok') applyBatch(li, fresh, 'peek');
            } catch (e) { /* the send below still asks */ }
        }
        const chosen = rowsToSend(li);
        if (!chosen.length) {
            release();
            return;
        }
        const sig = pileSig(li);
        let data = null;
        let ctrl = null;
        if (typeof AbortController !== 'undefined') ctrl = new AbortController();
        const timer = window.setTimeout(function () {
            if (!ctrl) return;
            try { ctrl.abort(); } catch (e) { /* already ended */ }
        }, SEND_MS);
        try {
            data = await postJson('/secretary/batch/deliver', {
                batch_id: li.dataset.batch,
                sig: sig,
                line_ids: chosen,
            }, ctrl ? ctrl.signal : undefined);
        } catch (e) {
            data = null;
        }
        window.clearTimeout(timer);
        if (data && data.error === 'empty') {
            release();
            return;
        }
        if (data && data.error === 'not_accredited') {
            takeAccreditation(data.accreditation);
            release();
            showAccreditation();
            return;
        }
        if (!data || data.status !== 'ok') {
            li.dataset.deliverFailed = '1';
            markPileDirty(li);
            askNoted(t('batch_send_failed', 'Could not send.'));
            release();
            return;
        }
        delete li.dataset.deliverFailed;
        applyBatch(li, data);
        (data.tracks || []).forEach(function (row) {
            if (!row || !row.track_id) return;
            const tr = li.querySelector('tr[data-line="' + row.line_id + '"]');
            if (tr) tr.dataset.track = String(row.track_id);
        });
        // What this press sent. A reading that landed in the answer
        // was not in that press, so the button blinks again.
        li.dataset.sentDirty = '';
        li.dataset.sentSig = sig;
        rememberPile(li);
        if (pileGrew(li)) markPileDirty(li);
        release();
        tellPocket(t('batch_sent', 'Sent.'));
        if (appInFront()) playCue('ready', false, true);
    }

    /** The text of a shared row: its lines, then its table as CSV in this language. */
    function shareText(share) {
        const conv = csvConventions();
        const lines = (share.text || []).map(String);
        const table = share.table;
        if (!table || !(table.rows || []).length) return lines.join('\n').trim();
        const numeric = table.numeric || [];
        if (lines.length) lines.push('');
        lines.push((table.head || []).map(function (key) {
            return csvCell(key, conv, false);
        }).join(conv.sep));
        table.rows.forEach(function (row) {
            lines.push(row.map(function (value, index) {
                return csvCell(value == null ? '' : String(value), conv, !!numeric[index]);
            }).join(conv.sep));
        });
        return lines.join('\n').trim();
    }

    /** The amounts of the shared rows, added. ``nd`` when none has one. */
    function shareSum(rows) {
        let sum = 0;
        let any = false;
        rows.forEach(function (one) {
            const cleaned = String(one.share.amount || '');
            if (!cleaned || cleaned === '.') return;
            const n = Number(cleaned);
            if (!isFinite(n)) return;
            any = true;
            sum += n;
        });
        return any ? String(Math.round(sum * 100) / 100) : 'nd';
    }

    async function shareBatch(li) {
        const card = captureCard(li.dataset.capture);
        const who = fileBit((els.whoUserValue && els.whoUserValue.textContent) || '');
        const chosen = [];
        li.querySelectorAll('tr.batch-line').forEach(function (tr) {
            const box = tr.querySelector('input[type="checkbox"]');
            if (!box || box.disabled || !box.checked) return;
            let fields = null;
            let share = null;
            try { fields = JSON.parse(tr.dataset.fields || 'null'); } catch (e) { fields = null; }
            try { share = JSON.parse(tr.dataset.sharing || 'null'); } catch (e) { share = null; }
            if (!fields || !Object.keys(fields).length || !share) return;
            chosen.push({
                fields: fields,
                kind: tr.dataset.kind || '',
                share: share,
                thumb: (tr.querySelector('img') || {}).src || '',
            });
        });
        if (!chosen.length) {
            askNoted(t('batch_need_rows', 'Select at least one photo.'));
            return;
        }
        const used = {};
        const files = [];
        for (let i = 0; i < chosen.length; i += 1) {
            const one = chosen[i];
            let stem = [one.share.name, who, one.share.amount || 'nd'].filter(Boolean).join('_');
            if (used[stem]) {
                used[stem] += 1;
                stem = stem + '_' + used[stem];
            } else {
                used[stem] = 1;
            }
            const text = shareText(one.share);
            const data = {};
            if (one.kind) data.kind = one.kind;
            Object.keys(one.fields).forEach(function (key) { data[key] = one.fields[key]; });
            files.push({ name: stem + '.json', bytes: new TextEncoder().encode(JSON.stringify(data)) });
            files.push({ name: stem + '.txt', bytes: new TextEncoder().encode(text) });
            files.push({ name: stem + '.pdf', bytes: textPdfBytes(text) });
            if (one.thumb) {
                try {
                    const photo = doorPhotoPath(one.thumb)
                        ? await loadDoorPhoto(one.thumb) : one.thumb;
                    const resp = photo ? await fetch(photo) : null;
                    if (resp && resp.ok) {
                        files.push({
                            name: stem + '.jpg',
                            bytes: new Uint8Array(await resp.arrayBuffer()),
                        });
                    }
                } catch (e) { /* the json, the text and the pdf still go */ }
            }
        }
        const now = new Date();
        const pad = function (n) { return String(n).padStart(2, '0'); };
        const stamp = now.getFullYear() + pad(now.getMonth() + 1) + pad(now.getDate())
            + '.' + pad(now.getHours()) + pad(now.getMinutes());
        const word = fileBit((card.share && card.share.name) || card.code);
        const name = stamp + '_' + word + '_' + chosen.length + '_' + who + '_'
            + shareSum(chosen) + '.zip';
        const zip = zipStore(files);
        const bridge = window.AndroidShare || (typeof AndroidShare !== 'undefined' ? AndroidShare : null);
        if (bridge && bridge.shareZip) {
            bridge.shareZip(name, b64Bytes(zip));
            endPick(li);
            return;
        }
        if (navigator.share && navigator.canShare) {
            const file = new File([zip], name, { type: 'application/zip' });
            if (navigator.canShare({ files: [file] })) {
                navigator.share({ files: [file] }).then(function () {
                    endPick(li);
                }).catch(function () {});
            }
        }
    }

    function textPdfBytes(text) {
        const measure = document.createElement('canvas').getContext('2d');
        if (!measure) return new Uint8Array(0);
        measure.font = '16px sans-serif';
        const wrapped = [];
        text.split(/\n/).forEach(function (line) {
            const clean = line.replace(/\s+/g, ' ').trim();
            if (!clean) return;
            wrapLine(measure, clean, 520).forEach(function (row) { wrapped.push(row); });
        });
        if (!wrapped.length) wrapped.push(' ');
        const images = [];
        for (let i = 0; i < wrapped.length; i += 34) {
            const jpeg = pageJpeg(wrapped.slice(i, i + 34));
            if (jpeg) images.push(jpeg);
        }
        if (!images.length) return new Uint8Array(0);
        return pdfFromJpegs(images);
    }

    function sharePdf(root) {
        const text = textFrom(root);
        if (!text) return;
        const name = 'secretary.pdf';
        const bytes = textPdfBytes(text);
        if (!bytes.length) return;
        let binary = '';
        for (let i = 0; i < bytes.length; i += 1) binary += String.fromCharCode(bytes[i]);
        try {
            const bridge = window.AndroidShare || AndroidShare;
            bridge.sharePdf(name, btoa(binary));
        } catch (e) { /* this app build cannot hand a file to Android */ }
    }

    function openShareMenu(anchor, root) {
        closeShareMenu();
        const ready = {
            txt: textFrom(root),
            json: jsonFrom(root),
        };
        const veil = document.createElement('button');
        veil.type = 'button';
        veil.className = 'share-veil';
        veil.setAttribute('aria-label', t('cancel', 'Cancel'));
        veil.onclick = function () { closeShareMenu(); };
        const menu = document.createElement('div');
        menu.className = 'share-menu';
        [
            ['txt', t('share_txt', 'Text')],
            ['json', t('share_json', 'JSON')],
            ['pdf', t('share_pdf', 'PDF')],
        ].forEach(function (pair) {
            menu.appendChild(shareMenuItem(pair[0], pair[1], ready, root));
        });
        document.body.appendChild(veil);
        document.body.appendChild(menu);
        const box = anchor.getBoundingClientRect();
        const width = menu.offsetWidth || 120;
        const left = Math.max(8, Math.min(box.right - width, window.innerWidth - width - 8));
        menu.style.left = left + 'px';
        menu.style.top = (box.bottom + 4) + 'px';
        enterLayer('share');
    }

    function textFrom(root) {
        function walk(el) {
            if (!el || el.nodeType !== 1) return '';
            if (el.tagName === 'BUTTON') return '';
            if (el.tagName === 'BR') return '\n';
            if (el.tagName === 'TABLE') {
                return Array.prototype.map.call(el.querySelectorAll('tr'), function (row) {
                    return Array.prototype.map.call(row.children, function (td) {
                        return (td.textContent || '').replace(/\s+/g, ' ').trim();
                    }).filter(Boolean).join(' · ');
                }).filter(Boolean).join('\n');
            }
            if (el.classList && el.classList.contains('draft-field')) {
                const name = el.querySelector('.draft-name');
                const value = el.querySelector('.draft-value');
                return ((name && name.textContent) || '').trim()
                    + ': ' + ((value && value.textContent) || '').trim();
            }
            if (/^H[1-6]$/.test(el.tagName)) return (el.textContent || '').trim();
            const bits = [];
            Array.prototype.forEach.call(el.childNodes, function (child) {
                if (child.nodeType === 3) {
                    const said = child.textContent
                        .replace(/\r\n/g, '\n')
                        .replace(/[ \t]+/g, ' ')
                        .replace(/[ \t]*\n[ \t]*/g, '\n')
                        .trim();
                    if (said) bits.push(said);
                } else if (child.nodeType === 1) {
                    const part = walk(child);
                    if (part) bits.push(part);
                }
            });
            return bits.join('\n');
        }
        return walk(root).replace(/\n{3,}/g, '\n\n').trim();
    }

    function csvConventions() {
        const csv = branding.csv || {};
        return {
            sep: (typeof csv.sep === 'string' && csv.sep) ? csv.sep : ',',
            decimal: (typeof csv.decimal === 'string' && csv.decimal) ? csv.decimal : '.',
            quote: (typeof csv.quote === 'string' && csv.quote) ? csv.quote : '"',
        };
    }

    function csvNumber(text, decimal) {
        const raw = String(text || '').trim();
        if (!raw || decimal === '.' || !/^-?\d+\.\d+$/.test(raw)) return raw;
        return raw.replace('.', decimal);
    }

    function csvCell(text, conv, numeric) {
        let value = String(text || '').trim();
        if (numeric) value = csvNumber(value, conv.decimal);
        const sep = conv.sep;
        const quote = conv.quote;
        if (
            value.indexOf(sep) >= 0
            || value.indexOf(quote) >= 0
            || value.indexOf('\n') >= 0
            || value.indexOf('\r') >= 0
        ) {
            value = quote + value.split(quote).join(quote + quote) + quote;
        }
        return value;
    }

    function jsonFrom(root) {
        const kept = root && root.getAttribute && root.getAttribute('data-share');
        if (kept) return kept;
        const blocks = [];
        function walk(el) {
            if (!el || el.nodeType !== 1) return;
            if (el.tagName === 'BUTTON') return;
            if (el.tagName === 'TABLE') {
                const rows = Array.prototype.map.call(el.querySelectorAll('tr'), function (row) {
                    return Array.prototype.map.call(row.children, function (td) {
                        return (td.textContent || '').replace(/\s+/g, ' ').trim();
                    });
                });
                blocks.push({
                    type: 'table',
                    columns: rows[0] || [],
                    rows: rows.slice(1),
                });
                return;
            }
            if (el.classList && el.classList.contains('draft-fields')) {
                const items = [];
                el.querySelectorAll('.draft-field').forEach(function (row) {
                    const name = row.querySelector('.draft-name');
                    const value = row.querySelector('.draft-value');
                    items.push({
                        label: ((name && name.textContent) || '').trim(),
                        value: ((value && value.textContent) || '').trim(),
                    });
                });
                if (items.length) blocks.push({ type: 'fields', items: items });
                return;
            }
            if (/^H[1-6]$/.test(el.tagName)) {
                const text = (el.textContent || '').trim();
                if (text) blocks.push({ type: 'heading', text: text });
                return;
            }
            let loose = '';
            Array.prototype.forEach.call(el.childNodes, function (child) {
                if (child.nodeType === 3) loose += child.textContent;
                else if (child.nodeType === 1) walk(child);
            });
            loose = loose.replace(/\s+/g, ' ').trim();
            if (loose) blocks.push({ type: 'text', text: loose });
        }
        walk(root);
        return JSON.stringify({ blocks: blocks });
    }

    function iconRow(li) {
        let row = li.querySelector('.icon-row');
        if (row) return row;
        row = document.createElement('div');
        row.className = 'icon-row';
        li.insertBefore(row, li.firstChild);
        return row;
    }

    function armTraceShare(li) {
        if (!li || li.querySelector('.share-bit')) return;
        const btn = shareButton(li);
        const head = li.querySelector('.trace-line') || li;
        head.appendChild(btn);
    }

    function armAiShare(li) {
        if (!li || li.classList.contains('is-wait') || li.classList.contains('trace')
                || li.classList.contains('list-kept') || li.classList.contains('draft-card')) {
            return;
        }
        if (!li.querySelector('.share-bit')) iconRow(li).appendChild(shareButton(li));
    }

    function pencilBlocked(btn) {
        if (phoneWorking()) return true;
        if (draft) return true;
        if (listDraft && !(btn && btn.classList.contains('list-pencil'))) return true;
        return false;
    }

    function editPencil(go, fromList) {
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'edit-pencil' + (fromList ? ' list-pencil' : '');
        btn.setAttribute('aria-label', t('fab_edit', 'Change'));
        btn.innerHTML = PENCIL;
        btn.disabled = pencilBlocked(btn);
        on(btn, 'click', function (ev) {
            ev.preventDefault();
            ev.stopPropagation();
            if (pencilBlocked(btn)) return;
            go();
        });
        return btn;
    }

    function kindCanEdit(key) {
        const kind = draftKinds.find(function (row) { return row.key === key; });
        return !!(kind && kind.edit);
    }

    /**
     * Talk has one card. A finished add or edit has nothing pending.
     * Only a card still being said asks before it is replaced. A list
     * is not that card: opening the edit takes the microphone off it.
     */
    function editIsPending() {
        if (!draft || draft.listing) return false;
        if (draft.sent || draft.waiting) return false;
        return !!draft.touched;
    }

    function holdList() {
        if (!listDraft) return;
        listDraft.held = true;
        listDraft.busy = false;
        listDraft.note = '';
        paintListFilter();
    }

    function unholdList() {
        if (!listDraft || !listDraft.held) return;
        listDraft.held = false;
        listDraft.busy = false;
        listDraft.note = '';
        // The eye stays where the edit was. The filter is a long way up.
        listDraft.leavePlace = true;
        paintListFilter();
        paintTalk();
    }

    function openRecordForEdit(key, id) {
        const go = function () {
            if (listDraft) holdList();
            const opened = openDraft(key, id);
            if (opened && opened.then) {
            opened.then(function () {
                if (listDraft && listDraft.held && draft) paintListFilter();
                const edit = document.getElementById('draft-card');
                if (edit) showCardHead(edit);
            });
            }
        };
        if (!editIsPending()) {
            go();
            return;
        }
        askConfirm(t('leave_card', 'Leave this and open that one?'), go);
    }

    /**
     * The number is the server's. Inventing 100 here would drift.
     */
    function overLimitNote(data) {
        const n = data && data.limit;
        if (!data || !data.more || !(n > 0)) return '';
        return t(
            'draft_over_limit',
            'There are more than %s records. Refine the search.',
        ).replace('%s', String(n));
    }

    /**
     * From the first row the list can be folded. Open by default; tap
     * the count to close it. Same line for the table and for select.
     * A full list says how many rows it has. One cut at the cap says
     * that, as >50, instead of pretending those are all of them.
     */
    function foldAt() {
        const n = branding && branding.fold_at;
        if (n === 0) return 0;
        return n > 0 ? n : 1;
    }

    function rowMark(n, more, limit) {
        if (more && limit > 0) return '>' + String(limit);
        return t('list_rows', '%s rows').replace('%s', String(n));
    }

    function foldWrap(node, n, more, limit) {
        const at = foldAt();
        if (!node || !at || n < at) return node;
        const wrap = document.createElement('details');
        wrap.className = 'list-fold';
        wrap.open = true;
        const sum = document.createElement('summary');
        sum.textContent = rowMark(n, more, limit);
        wrap.appendChild(sum);
        if (node.parentNode) {
            node.parentNode.insertBefore(wrap, node);
        }
        wrap.appendChild(node);
        return wrap;
    }

    function foldListTable(li, data) {
        const table = li.querySelector('table');
        if (!table) return;
        foldWrap(
            table,
            table.querySelectorAll('tbody tr').length,
            !!(data && data.more),
            data && data.limit,
        );
    }

    async function listRun() {
        if (!listDraft) return;
        if (listDraft.picking && listDraft.picked) {
            const key = listDraft.key;
            const rid = listDraft.picked;
            closeList();
            openDraft(key, rid);
            return;
        }
        if (
            listDraft.picking
            && listDraft.searched
            && (listDraft.matches || []).length
        ) {
            paintListFilter();
            playCue('ready').then(function () {
                speak(t('pick_one', 'Choose one'));
            });
            return;
        }
        const key = listDraft.key;
        const id = listDraft.id;
        draftSays('draft_looking', 'Looking for it…');
        let data = null;
        try {
            data = await postJson('/secretary/list/run', {
                key: key,
                draft_id: id,
                table_id: listDraft.tableId || '',
                values: listDraft.values,
            });
        } catch (e) {
            draftStopped('');
            return;
        }
        markTurnClosed();
        if (!listDraft) return;
        if (listDraft.picking) {
            const rows = (data && data.rows) || [];
            if (!data || data.status !== 'ok' || !rows.length) {
                draftStopped(t(
                    'draft_nofind', 'Nothing came up. Say it another way.',
                ));
                return;
            }
            lastAsked = '';
            if (rows.length === 1) {
                closeList();
                openDraft(key, rows[0].id);
                return;
            }
            listDraft.matches = rows;
            listDraft.more = !!(data && data.more);
            listDraft.limit = (data && data.limit) || 0;
            listDraft.searched = true;
            listDraft.picked = 0;
            listDraft.busy = false;
            listDraft.note = overLimitNote(data);
            paintListFilter();
            const pick = listDraft.note || t('pick_one', 'Choose one');
            tellPocket(pick);
            resultCue().then(function () { speak(pick); });
            return;
        }
        if (!data || data.status !== 'ok' || !data.html) {
            draftStopped(t(
                'draft_nofind', 'Nothing came up. Say it another way.',
            ));
            return;
        }
        // The table is not the answer to a sentence already in the thread.
        // An older question must not ride out again just because a row was
        // tapped: the tap is the question.
        lastAsked = '';
        if (listDraft && data.table_id) listDraft.tableId = data.table_id;
        paintListResult(data.html, data);
        resultCue(t('reply_ready', 'Reply ready.'));
        // The table is in the thread. The filter stays: the next sentence
        // is how it gets narrower. Cancel is what puts it away.
        if (listDraft) {
            listDraft.busy = false;
            listDraft.note = '';
            paintListFilter();
        }
    }

    /**
     * An add or an edit is not thrown away on the first tap.
     * A plan already waiting is cancelled with the card, so it does not
     * stay in the queue.
     */
    function askCancelDraft() {
        if (!draft || draft.listing) return;
        if (!draft.touched && !draft.sent) {
            closeDraft();
            return;
        }
        askConfirm(t('cancel_card', 'Cancel this card?'), confirmCancelDraft);
    }

    async function confirmCancelDraft() {
        if (!draft || draft.listing) return;
        const verificationId = draft.card;
        if (!verificationId) {
            closeDraft();
            return;
        }
        let res = null;
        try {
            res = await postJson('/secretary/verification/cancel', {
                verification_id: verificationId,
                session_id: localStorage.getItem(SID) || null,
            });
        } catch (e) {
            return;
        }
        if (!res || res.success === false) return;
        pendingCards = pendingCards.filter(function (card) {
            return card.verification_id !== verificationId;
        });
        paintInbox();
        if (res.session_id) {
            try { localStorage.setItem(SID, String(res.session_id)); } catch (err) { /* ignore */ }
        }
        if (res.trace) paintTrace(res.trace, true);
        releaseDraft();
        unholdList();
        if (inboxOpen) showInbox();
    }

    function askCancelList() {
        if (!listDraft) return;
        parkList();
    }

    /**
     * The list stops listening. The filter and the table stay.
     * The round button can start another. With AI, Talk stays for a sentence.
     */
    function parkList() {
        const id = listDraft && listDraft.id;
        const tid = (listDraft && listDraft.tableId) || '';
        const card = document.getElementById('list-filter');
        listDraft = null;
        if (card) {
            card.removeAttribute('id');
            if (tid) card.dataset.table = tid;
            const actions = card.querySelector('.draft-actions');
            if (actions) actions.remove();
            const note = card.querySelector('.draft-working');
            if (note) note.remove();
            card.querySelectorAll('.list-refine').forEach(function (btn) {
                btn.disabled = false;
            });
        }
        if (!draft) {
            stampDraft('');
            markDraftShut();
        }
        markTurnClosed();
        paintTalk();
        paintReplay();
        if (id) dropDraft(id);
    }

    /**
     * Cancelled, or gone from under us. The row goes with the card, or the
     * next look brings back a script nobody is dictating any more.
     */
    function closeDraft(alreadyGone) {
        cancelWarnSpeech();
        const id = draft && draft.id;
        draft = null;
        if (!listDraft) {
            stampDraft('');
            markDraftShut();
        }
        markTurnClosed();
        const card = document.getElementById('draft-card');
        if (card) card.remove();
        paintTalk();
        paintReplay();
        if (id && !alreadyGone) dropDraft(id);
        unholdList();
        unstickThread();
    }

    function closeList(alreadyGone) {
        const id = listDraft && listDraft.id;
        listDraft = null;
        if (!draft) {
            stampDraft('');
            markDraftShut();
        }
        markTurnClosed();
        const card = document.getElementById('list-filter');
        if (card) card.remove();
        paintTalk();
        paintReplay();
        if (id && !alreadyGone) dropDraft(id);
        unstickThread();
    }

    /**
     * The row behind a card that is gone from the screen.
     *
     * What was filled stays in the thread, with the time. An empty card
     * that was only opened is not a trace.
     */
    function dropDraft(id) {
        postJson('/secretary/draft/close', { draft_id: id })
            .then(function (data) {
                if (data && data.session_id) {
                    try { localStorage.setItem(SID, String(data.session_id)); } catch (e) { /* ignore */ }
                }
                if (data && data.trace) paintTrace(data.trace, true);
            })
            .catch(function () { /* the sweep gets it */ });
    }

    /**
     * Sent, and still yours until you authorise it.
     *
     * The card stays because it is the only place the whole record is
     * written down in the words it was said in, and because the window to
     * fix it is exactly now: the authorisation on screen is this same
     * script read back, so «el comercial es fulano, no mengano» has to
     * land on it. What that costs is the authorisation being torn up and
     * asked again, which is cheaper than saying all of it twice.
     */
    function settleDraft(verificationId) {
        if (!draft) return;
        draft.sent = true;
        draft.card = verificationId || '';
        draft.busy = false;
        draft.choices = [];
        draft.note = t('draft_sent', 'Card complete: modify or validate.');
        paintDraft();
        paintTalk();
        warnLater(draft, draft.note);
    }

    /**
     * Authorised, or thrown away. Either way it stops being the script
     * that is open and becomes what was dictated, and nothing else.
     */
    function releaseDraft() {
        const card = document.getElementById('draft-card');
        if (card) card.remove();
        draft = null;
        if (!listDraft) {
            stampDraft('');
            markDraftShut();
        }
        markTurnClosed();
        paintTalk();
        unholdList();
        unstickThread();
    }

    /**
     * The card, built from what the server says it holds.
     *
     * The state is a row over there, so this is the only place it is read
     * and there is nothing here to keep in step with it. A cold start, a
     * phone out of a pocket and an ordinary look at the thread all come
     * through here with the same answer.
     */
    /**
     * When the card last moved, left where the app shell can read it.
     *
     * Leaving with a sentence in the air, the shell has to tell «still
     * being placed» from «placed, and here is what it needs». It cannot
     * ask the frozen page and it has nothing to compare against, so it
     * takes this on the way out and waits for the server to say something
     * newer. Not part of the card: it moves on every answer, including the
     * ones that changed nothing.
     */
    function stampDraft(at) {
        try {
            if (at) localStorage.setItem(DRAFT_AT, String(at));
            else localStorage.removeItem(DRAFT_AT);
        } catch (e) { /* ignore */ }
    }

    /** The card is up. Stays up after a sentence lands, unlike the turn mark. */
    function markDraftOpen() {
        try { localStorage.setItem(DRAFT_OPEN, '1'); } catch (e) { /* ignore */ }
    }

    function markDraftShut() {
        try { localStorage.removeItem(DRAFT_OPEN); } catch (e) { /* ignore */ }
    }

    /** What a card holds, in one string, so two of them can be compared. */
    function draftMark(d) {
        if (!d) return '';
        return JSON.stringify([
            d.id, d.values, d.labels, d.choices, d.missing, d.proposed,
            !!d.touched, !!d.waiting, d.card || 0,
            !!d.picking,
        ]);
    }

    function showDraft(state, hold) {
        if (!state || !state.draft_id) return;
        markDraftOpen();
        stampDraft(state.at);
        const fresh = {
            id: state.draft_id,
            key: state.key,
            script: state.script,
            record: state.record || null,
            values: state.values || {},
            labels: state.labels || {},
            choices: state.choices || [],
            missing: state.missing || [],
            proposed: state.proposed || [],
            busy: false,
            note: '',
            attention: state.note || '',
            touched: !!state.touched,
            sent: !!state.verification_id,
            card: state.verification_id || 0,
        };
        // Asked on every look at the app, and most looks find it exactly
        // as it was left. Painted again it would read the card out loud
        // again: put the phone away, take it out, and it announces what
        // is still to say as if something had just happened.
        if (draft && draftMark(draft) === draftMark(fresh)) return;
        draft = fresh;
        paintTalk();
        if (hold) {
            // A field changed. This is the card as it is now, not the
            // plan it had a moment ago, and not a reason to close it.
            paintDraft();
            if ((draft.missing || []).length) draftWaits();
            return;
        }
        if (draft.sent) {
            draft.note = t('draft_sent', 'Card complete: modify or validate.');
            draft.busy = false;
            paintDraft();
            paintTalk();
            warnLater(draft, draft.note);
            return;
        }
        if (draft.record && !draft.touched) {
            // The title and the talk button already say this is an edit.
            // A sentence on top of that is noise while you are only looking.
            paintDraft();
            return;
        } else if (draft.touched) {
            // A sentence has landed. The server says what to do next
            // (pick a select, say what is left, or authorise the write).
            // A card just opened owes every field, and listing them names
            // what the first sentence is about to fill.
            if (draft.attention) draftTells(draft.attention);
            else draftWaits();
        } else {
            // Nothing said yet. The fields still have to be on screen:
            // the spoken list waits for the sentence, and skipping the
            // paint left the button opening nothing.
            paintDraft();
        }
        // The sentence that finished it may have landed while the phone
        // was frozen. Nothing is written by asking again, and the card
        // that closes it is read before anything exists.
        draftDone();
    }

    /**
     * What the card holds now, asked rather than remembered.
     *
     * Android freezes the app the moment you switch away and kills the
     * request in the air with it. Held on the phone, a sentence died with
     * its request and there was no way to know whether it had landed; held
     * over there, the question is not «did it work» but «how is it», and
     * that one always has an answer.
     */
    async function refreshDraft() {
        if (!apiKey() || !isStandalone()) return;
        // Deciding which record is the one thing that is not written down
        // over there: the list of names is on the screen and nowhere else.
        if (draft && draft.finding) return;
        if (listDraft && listDraft.picking && (listDraft.matches || []).length) {
            return;
        }
        let data = null;
        try {
            data = await postJson('/secretary/draft/state', {});
        } catch (e) {
            return;  // out of reach: the next look asks again
        }
        if (!data || data.status !== 'ok') return;
        // Back on the card, whatever was landing has landed. Left on, the
        // mark sends a service off on the next switch to wait three
        // minutes for a sentence that arrived while it was being read. A
        // turn of its own still running owns the mark and keeps it.
        // A sentence being placed is not a turn, and this look runs the
        // moment the app goes to the back. Clearing the mark then made the
        // shell read an empty card as a finished one and announce every
        // field the sentence was about to fill.
        if (!turnJobId && !turnWait
                && !(draft && draft.busy)
                && !(listDraft && listDraft.busy)) markTurnClosed();
        // Its authorisation was resolved on another screen: the server
        // already closed the card and wrote its line into the thread.
        if (data.trace) {
            paintTrace(data.trace, true);
            loadPending();
        }
        const add = data.draft && data.draft.draft_id ? data.draft : null;
        const listed = data.listing && data.listing.draft_id
            ? data.listing : null;
        if (!add) {
            if (draft) closeDraft(true);
        } else {
            showDraft(add);
        }
        if (!listed) {
            if (listDraft) closeList(true);
        } else {
            showList(listed);
        }
    }

    /** What was just said, against the script. */
    async function draftSay(said) {
        if (scriptBlocked()) {
            markTurnClosed();
            return;
        }
        if (draft && draft.readonly) {
            sayOffline();
            markTurnClosed();
            return;
        }
        if (draft) {
            // Still deciding which record: what was said is its name, not a
            // field of it.
            if (draft.finding) return findSay(said);
            draftSays('draft_placing', 'Placing what you said…');
            return draftSends({ draft_id: draft.id, said: said });
        }
        if (listDraft) return listSay(said);
    }

    /**
     * A sentence, or a row tapped off a list. Both are the same move: the
     * card over there takes it, writes down what it did, and says how it
     * stands now. Nothing here has to survive the trip —the phone can be
     * put away mid-sentence and the answer is waiting on the way back.
     */
    async function draftSends(body, opening) {
        const id = draft && draft.id;
        let data = null;
        try {
            data = await postJson('/secretary/draft/say', body);
        } catch (e) {
            // The app went to the back with the request in the air. What
            // it did is written down over there, so coming back reads it
            // instead of asking for the sentence a second time. The mark
            // stays on: it is the app shell's cue that something is still
            // landing, and it is the shell that will say so.
            return;
        }
        // Landed here. The turn mark drops, but the card stays open, and
        // that is what the shell reads on the way out: the page is not
        // frozen, so this answer usually arrives before the shell looks,
        // and a mark that is already off used to mean silence.
        markTurnClosed();
        if (!draft || draft.id !== id) return;
        if (!data || data.status !== 'ok') {
            draftStopped(data && data.error);
            return;
        }
        stampDraft(data.at);
        draft.script = data.script;
        draft.values = data.values || {};
        draft.labels = data.labels || {};
        draft.choices = data.choices || [];
        draft.missing = data.missing || [];
        draft.proposed = data.proposed || [];
        if (opening && !(data.heard || []).length) {
            // «Create a notice» opens the card and says nothing for it.
            draft.busy = false;
            draft.note = '';
            paintDraft();
            paintTalk();
            return;
        }
        if (!(data.heard || []).length) {
            // Said so rather than left still: from this side a sentence
            // that fits nowhere and a provider that is down look the same,
            // and both mean say it again.
            draftStopped(t(
                'draft_unplaced',
                'I could not place that. Say it another way.',
            ));
            return;
        }
        draft.touched = true;
        draft.busy = false;
        draft.note = '';
        draft.attention = data.note || '';
        const previousCard = draft.card || '';
        draft.card = data.verification_id || '';
        draft.sent = !!draft.card;
        if (previousCard || draft.card) loadPending();
        if ((draft.choices || []).length) {
            if (draft.attention) draftTells(draft.attention);
            else draftWaits();
        } else if ((draft.missing || []).length) {
            draftWaits();
        } else {
            // Still a write. The authorisation speaks once, when it is
            // stored, not here and again there.
            paintDraft();
            paintTalk();
        }
        draftDone();
    }

    function draftPick(field, row) {
        if (!draft) return;
        if (draft.readonly || phoneDown() || linkDown) {
            sayOffline();
            return;
        }
        if (field === '__record__') {
            openDraft(draft.key, row.id);
            return;
        }
        // A tap on the list is the value. It is not a sentence, and it
        // does not wait on the model. The placing line is for speech.
        draft.busy = true;
        draft.note = '';
        paintDraft();
        draftSends({
            draft_id: draft.id,
            chose: { field: field, id: row.id, name: row.name },
        });
    }

    /**
     * Nothing owed means the script is over. No button for it: the whole
     * point is that you only ever talk, and the record is read once more on
     * the authorisation card before it exists.
     *
     * On one that already exists there is nothing owed to begin with, so
     * what closes it is having changed something instead.
     */
    function draftDone() {
        if (!draft || draft.busy || draft.listing || draft.finding) return;
        if ((draft.choices || []).length) return;
        if ((draft.missing || []).length) return;
        if (draft.record && !draft.touched) return;
        draftCreate();
    }

    async function draftCreate() {
        if (!draft) return;
        const id = draft.id;
        const record = draft.record;
        draftSays(
            record ? 'draft_saving' : 'draft_making',
            record ? 'That is it. Saving…' : 'That is everything. Creating it…',
        );
        // A correction rewrites the authorisation already waiting. Cancelling
        // it here left a cancelled row and then a second card.
        let data = null;
        try {
            data = await postJson('/secretary/draft/create', { draft_id: id });
        } catch (e) {
            draftStopped('');
            return;
        }
        if (data && data.status === 'ok') {
            settleDraft((data.plan || {}).verification_id);
            loadPending();
            return;
        }
        // It refused, and the reason is the only useful thing on screen.
        // Taken for a success, the script closed and nothing appeared.
        // Still owed: say which, in the words on the card. «incomplete»
        // and the generic retry are the same silence the pocket note was
        // built to replace.
        if (draft && data && (data.missing || []).length) {
            draft.card = '';
            draft.sent = false;
            draft.missing = data.missing;
            loadPending();
            draftWaits();
            return;
        }
        if (data && data.error === 'unchanged') {
            draftTells(t('draft_unchanged', 'Nothing changed.'));
            return;
        }
        if (draft) {
            draft.card = '';
            draft.sent = false;
            loadPending();
        }
        draftStopped(data && data.error);
    }

    function draftRow(field, card) {
        card = card || draft;
        const row = document.createElement('li');
        const locked = !!field.locked;
        const owed = !locked && !!field.required;
        const need = !locked && card.missing.indexOf(field.name) !== -1;
        const said = !!card.labels[field.name];
        // The card is the script: every line stays on it. Owed is the
        // asterisk the line asked for — add and edit are two scripts, so
        // the same column can be owed on one and offered on the other.
        // Empty on a record that already exists is not a gap. Locked is
        // the closing-line column: shown, never written.
        row.className = 'draft-field'
            + (need ? ' is-need' : (said ? ' is-done' : ''))
            + (owed ? ' is-owed' : '')
            + (locked || card.readonly ? ' is-locked' : '')
            + (card.record && !said && !need && !locked ? ' is-free' : '');
        const head = document.createElement('span');
        head.className = 'draft-head-line';
        const name = document.createElement('span');
        name.className = 'draft-name';
        name.textContent = field.label;
        head.appendChild(name);
        if (field.listable && !locked && (field.choices || []).length
                && (card === draft || card === listDraft)) {
            head.appendChild(fieldList(card, field));
        }
        row.appendChild(head);
        const tail = document.createElement('span');
        tail.className = 'draft-tail';
        const value = document.createElement('span');
        value.className = 'draft-value';
        value.textContent = card.labels[field.name] || '';
        tail.appendChild(value);
        if (said && (card.proposed || []).indexOf(field.name) !== -1) {
            // Nobody said it: the AI filled it in, and it can be changed.
            const guess = document.createElement('small');
            guess.className = 'draft-proposed';
            guess.textContent = t('draft_proposed', 'proposed');
            tail.appendChild(guess);
        }
        if (said && !locked && (card === draft || card === listDraft)) {
            const clear = document.createElement('button');
            clear.type = 'button';
            clear.className = 'field-clear';
            clear.setAttribute('aria-label', t('clear_field', 'Clear'));
            clear.textContent = '\u00d7';
            on(clear, 'click', function (ev) {
                ev.preventDefault();
                ev.stopPropagation();
                clearField(card, field.name);
            });
            tail.appendChild(clear);
        }
        row.appendChild(tail);
        return row;
    }

    /** The values this line can take. The same list a word would have opened. */
    function fieldList(card, field) {
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'field-list';
        btn.setAttribute('aria-label', t('field_list', 'Show the list'));
        btn.innerHTML = LOUPE;
        btn.disabled = !!card.busy;
        on(btn, 'click', function (ev) {
            ev.preventDefault();
            ev.stopPropagation();
            if (card.busy) return;
            openFieldList(card, field);
        });
        return btn;
    }

    function openFieldList(card, field) {
        const open = (card.choices || []).some(function (choice) {
            return choice.field === field.name && !choice.said;
        });
        card.choices = open ? [] : [{
            field: field.name,
            label: field.label,
            said: '',
            rows: field.choices || [],
            more: false,
        }];
        if (card === listDraft) paintListFilter();
        else paintDraft();
    }

    async function clearField(card, name) {
        if (!card || !name) return;
        const keptTable = card.tableId || '';
        let data = null;
        try {
            data = await postJson('/secretary/draft/clear', {
                draft_id: card.id,
                field: name,
            });
        } catch (e) {
            return;
        }
        if (!data || data.status !== 'ok') return;
        if (data.listing) {
            showList(data);
            if (listDraft && keptTable) listDraft.tableId = keptTable;
            if (data.waiting && !(data.choices || []).length) listRun();
            else if (listDraft) paintListFilter();
            return;
        }
        showDraft(data, true);
        loadPending();
    }

    function draftChoice(choice, listing) {
        const box = document.createElement('div');
        box.className = 'draft-choice';
        const head = document.createElement('p');
        head.className = 'draft-choice-head';
        // Nothing was said for it: it is the list of what can go in, not a
        // question about what was heard.
        head.textContent = choice.said
            ? choice.label + ': ' + choice.said
            : choice.label;
        box.appendChild(head);
        const list = document.createElement('ul');
        list.className = 'draft-rows';
        (choice.rows || []).forEach(function (row) {
            const item = document.createElement('li');
            const pick = document.createElement('button');
            pick.type = 'button';
            pick.textContent = row.name;
            if (row.detail) {
                // Three rows with the same name: where each one is, and how
                // often it has been used, is what tells them apart.
                const where = document.createElement('small');
                where.className = 'draft-row-detail';
                where.textContent = row.detail;
                pick.appendChild(where);
            }
            on(pick, 'click', function () {
                if (listing) {
                    listSay('', {
                        field: choice.field, id: row.id, name: row.name,
                    });
                    return;
                }
                draftPick(choice.field, row);
            });
            item.appendChild(pick);
            list.appendChild(item);
        });
        box.appendChild(list);
        if (!choice.rows || !choice.rows.length) {
            const none = document.createElement('p');
            none.className = 'draft-note';
            none.textContent = t('draft_none', 'Nothing found by that name.');
            box.appendChild(none);
        } else if (!choice.more) {
            // The list is a shortcut, never the only door. Anything on this
            // card can be said instead, including what is already filled in.
            const say = document.createElement('p');
            say.className = 'draft-note';
            say.textContent = t('draft_or_say', 'Or say it out loud.');
            box.appendChild(say);
        } else {
            const more = document.createElement('p');
            more.className = 'draft-note';
            more.textContent = t(
                'draft_more',
                'There are more. Say another word to narrow it down.',
            );
            box.appendChild(more);
        }
        return box;
    }

    function paintDraft() {
        if (!els.log) return;
        let card = document.getElementById('draft-card');
        if (!draft) {
            if (card) card.remove();
            paintReplay();
            return;
        }
        if (!card) {
            card = document.createElement('li');
            card.id = 'draft-card';
            els.log.appendChild(card);
        }
        card.className = 'assistant draft-card' + (draft.readonly ? ' is-readonly' : '');
        card.innerHTML = '';
        const head = document.createElement('h3');
        head.className = 'draft-head';
        // Said the same before and after it is sent: the card stays on the
        // screen, and «say the following» about a record already written
        // reads as something still owed.
        const heads = draft.script.heads || {};
        if (draft.finding || draft.record) {
            head.textContent = heads.edit || t('draft_head_edit', 'Edit %s')
                .replace('%s', draft.script.label);
        } else {
            head.textContent = heads.new || t('draft_head_new', 'New %s')
                .replace('%s', draft.script.label);
        }
        card.appendChild(head);
        const list = document.createElement('ul');
        list.className = 'draft-fields';
        (draft.script.fields || []).forEach(function (field) {
            list.appendChild(draftRow(field));
        });
        card.appendChild(list);
        (draft.choices || []).forEach(function (choice) {
            card.appendChild(draftChoice(choice));
        });
        if (draft.note) {
            const note = document.createElement('p');
            note.className = 'draft-working';
            if (draft.busy) {
                const spin = document.createElement('span');
                spin.className = 'draft-spin';
                spin.setAttribute('aria-hidden', 'true');
                note.appendChild(spin);
            }
            const said = document.createElement('span');
            said.textContent = draft.note;
            note.appendChild(said);
            card.appendChild(note);
        }
        const actions = document.createElement('div');
        actions.className = 'draft-actions';
        const no = document.createElement('button');
        no.type = 'button';
        no.className = 'ghost';
        no.textContent = t('cancel', 'Cancel');
        on(no, 'click', askCancelDraft);
        actions.appendChild(no);
        card.appendChild(actions);
        scrollThread();
        unstickThread();
        paintReplay();
        paintTalkToken();
    }

    function paintListFilter() {
        if (!els.log) return;
        if (!listDraft) {
            const live = document.getElementById('list-filter');
            if (live) live.removeAttribute('id');
            paintReplay();
            return;
        }
        let card = document.getElementById('list-filter');
        if (!card && listDraft.tableId) {
            card = document.querySelector(
                '.list-kept[data-table="' + listDraft.tableId + '"]',
            );
        }
        if (!card) {
            card = document.createElement('li');
            card.className = 'assistant list-kept';
            els.log.appendChild(card);
        }
        card.id = 'list-filter';
        card.classList.add('assistant');
        card.classList.add('list-kept');
        card.classList.remove('draft-card');
        if (listDraft.tableId) card.dataset.table = listDraft.tableId;
        const box = els.thread;
        const place = (listDraft.leavePlace && box) ? box.scrollTop : null;
        const keptBody = card.querySelector('.list-body');
        const keptTools = card.querySelector('.list-query');
        if (keptBody) keptBody.remove();
        if (keptTools) keptTools.remove();
        card.innerHTML = '';
        const head = document.createElement('h3');
        head.className = 'draft-head';
        head.textContent = listDraft.ask || listDraft.script.label || '';
        card.appendChild(head);
        const list = document.createElement('ul');
        list.className = 'draft-fields';
        (listDraft.script.fields || []).forEach(function (field) {
            list.appendChild(draftRow(field, listDraft));
        });
        card.appendChild(list);
        (listDraft.choices || []).forEach(function (choice) {
            card.appendChild(draftChoice(choice, true));
        });
        if (listDraft.picking) {
            const table = document.getElementById('list-result');
            if (table) table.remove();
            if ((listDraft.matches || []).length) {
                card.appendChild(paintPickOne());
            }
        }
        if (listDraft.note) {
            const note = document.createElement('p');
            note.className = 'draft-working';
            if (listDraft.busy) {
                const spin = document.createElement('span');
                spin.className = 'draft-spin';
                spin.setAttribute('aria-hidden', 'true');
                note.appendChild(spin);
            }
            const said = document.createElement('span');
            said.textContent = listDraft.note;
            note.appendChild(said);
            card.appendChild(note);
        }
        if (!(listDraft.held && draft)) {
            const actions = document.createElement('div');
            actions.className = 'draft-actions';
            const no = document.createElement('button');
            no.type = 'button';
            no.className = 'ghost';
            no.textContent = t('cancel', 'Cancel');
            on(no, 'click', askCancelList);
            actions.appendChild(no);
            if (listDraft.picking) {
                const yes = document.createElement('button');
                yes.type = 'button';
                yes.className = 'yes';
                yes.textContent = t('accept', 'Accept');
                on(yes, 'click', listRun);
                actions.appendChild(yes);
            }
            card.appendChild(actions);
        }
        if (keptTools) card.appendChild(keptTools);
        else paintListQuery(card, card._query, card.dataset.key);
        if (keptBody) card.appendChild(keptBody);
        stampCard(card);
        holdListHead(card);
        if (place != null && box) box.scrollTop = place;
        unstickThread();
        paintReplay();
        paintTalk();
    }

    /** The parameters stay in view. The rows grow underneath. */
    function holdListHead(card) {
        if (listDraft && listDraft.held && draft) return;
        if (listDraft && listDraft.leavePlace) {
            listDraft.leavePlace = false;
            return;
        }
        showCardHead(card);
    }

    function showCardHead(card) {
        const box = els.thread;
        const head = card && card.querySelector('.draft-head');
        if (!box || !head) return;
        const top = box.getBoundingClientRect().top;
        const bottom = box.getBoundingClientRect().bottom;
        const headTop = head.getBoundingClientRect().top;
        if (headTop >= top && headTop < bottom - 48) return;
        box.scrollTop += headTop - top;
    }

    function paintPickOne() {
        const box = document.createElement('div');
        box.className = 'draft-choice';
        const head = document.createElement('p');
        head.className = 'draft-choice-head';
        head.textContent = t('pick_one', 'Choose one');
        box.appendChild(head);
        const list = document.createElement('ul');
        list.className = 'draft-rows';
        (listDraft.matches || []).forEach(function (row) {
            const item = document.createElement('li');
            const pick = document.createElement('button');
            pick.type = 'button';
            pick.textContent = row.name;
            if (listDraft.picked === row.id) pick.className = 'is-picked';
            on(pick, 'click', function () {
                listDraft.picked = row.id;
                paintListFilter();
            });
            item.appendChild(pick);
            list.appendChild(item);
        });
        box.appendChild(foldWrap(list, (listDraft.matches || []).length,
            !!(listDraft && listDraft.more), listDraft && listDraft.limit));
        return box;
    }

    function offerTurn(text, replaced) {
        const payload = onlyText(text).trim();
        if (!payload || turnBusy || turnAbort) {
            markTurnClosed();
            return;
        }
        // Any turn, not only the one that follows the button: a tap on a
        // pick, a date or "ask again" is the same job the shell watches
        // when the phone goes in a pocket.
        markTurnOpen();
        turnFlight = sendTurn(payload, replaced);
    }

    /**
     * A sentence fixed while it thinks means the turn in flight was asked
     * the wrong question: stop it and ask again, instead of queueing an
     * answer nobody wants.
     */
    async function replaceTurn(text) {
        const flight = turnFlight;
        // Waited for: the corrected sentence must arrive at a server that
        // already knows the old turn is off, or it is handed back that very
        // turn as the answer and the fix is lost.
        if (turnJobId) {
            try {
                await postJson('/secretary/turn/cancel', { job_id: turnJobId });
            } catch (e) { /* it may be over already */ }
        }
        abortTurnNow();
        try {
            await flight;
        } catch (e) { /* the turn we just dropped */ }
        offerTurn(text, true);
    }

    /**
     * The engine named a walkie script that is already on this phone.
     * Same cards as the floating button: a key that is not offered is ignored.
     */
    async function openWalkieScript(spec) {
        if (!spec || !spec.key) return;
        const kind = draftKinds.find(function (row) {
            return row.key === spec.key;
        });
        if (!kind) return;
        const job = spec.job;
        // A listing stays in the AI reply. The FAB list card is the
        // filter script, not a substitute for the table the engine drew.
        if (job === 'list') {
            return;
        }
        if (job === 'edit') {
            if (!kind.edit) return;
            findDraft(kind);
            return;
        }
        if (kind.make === false) return;
        await openDraft(kind.key);
        // The sentence that opened it is the first one said to it. A card
        // that was already being filled in keeps what it has.
        if (!spec.said || !draft || draft.key !== kind.key) return;
        if (draft.record || draft.touched || draft.readonly) return;
        draftSays('draft_placing', 'Placing what you said…');
        await draftSends({ draft_id: draft.id, said: spec.said }, true);
    }

    function applyTurnResult(pending, data, resp) {
        if (data.session_id) localStorage.setItem(SID, String(data.session_id));
        if (data.status === 'cancelled') {
            fillBubble(
                pending,
                t('generation_cancelled', 'Generation cancelled.'),
            );
            paintInbox();
            return;
        }
        const reply = onlyText(data.reply) || errorText(data, resp);
        const spoken = onlyText(data.reply_speak);
        try { fillBubble(pending, reply, true); } catch (e) { /* text stays if the bar throws */ }
        const audible = spoken || plainReply(reply);
        if (audible) rememberSpoken(audible);
        try {
            if (data.status === 'ok') {
                mergePendingCards(data.pending || []);
                loadPending();
                if (data.script && data.script.key) {
                    openWalkieScript(data.script);
                } else {
                    showPick(data.pick || [], data.message);
                }
                const pocket = spoken || onlyText(reply) || t(
                    'reply_ready', 'Reply ready.',
                );
                tellPocket(pocket);
                if (appInFront()) {
                    if (spoken && soundOn('ready')) {
                        playCue('ready').then(function () { speak(spoken); });
                    } else if (spoken) {
                        speak(spoken);
                    } else {
                        playCue('ready');
                    }
                }
            } else if (data.error === 'api_key_required') {
                keyLocked = false;
                paintGate();
            }
        } catch (e) { /* reply is already on screen */ }
        paintInbox();
    }

    /**
     * Where the turn stands, asked of the server rather than guessed.
     *
     * `done` it is over and on the screen. `live` the server is still
     * thinking and this phone merely lost the stream. `lost` there is no
     * answer coming. Told apart because only the last one is a failure:
     * read as one, a phone that went to sleep threw away a turn that was
     * about to answer.
     */
    async function settleWaitBubble(pending) {
        try {
            const data = await postJson('/secretary/session', {
                session_id: currentSessionId() || null,
            });
            if (!data || data.status !== 'ok') return 'live';
            if (data.session_id) localStorage.setItem(SID, String(data.session_id));
            setPendingCards(data.pending || []);
            if (data.job && data.job.id) {
                turnJobId = data.job.id;
                persistJob(data.job.id);
                if (data.job.status_text) setWaitStatus(pending, data.job.status_text);
                return 'live';
            }
            if (data.job_done) {
                applyTurnResult(pending, data.job_done, { ok: true });
                forgetJob();
                return 'done';
            }
            return 'lost';
        } catch (e) {
            // Unreachable is not gone. Keeping the number costs nothing;
            // throwing it away costs the answer.
            return 'live';
        }
    }

    /**
     * The stream broke and the turn did not.
     *
     * Android freezes the web view the moment Home is pressed, which cuts
     * the connection the reply comes down. Counted as a failure, that
     * ended the turn with «Network error» and forgot its number: the
     * server went on thinking and the answer had nowhere to land. The
     * bubble waits instead, and coming back picks it up again.
     */
    function turnParked(pending) {
        turnWait = pending;
        setWaitStatus(pending, t('turn_parked', 'Still thinking. It will come back.'));
    }

    /** Not finished: whether that is a pause or the end of it. */
    async function parkOrFail(pending, stands) {
        const how = stands || await settleWaitBubble(pending);
        if (how === 'done') return true;
        if (how === 'lost') {
            fillBubble(pending, t('network_error', 'Network error'));
            forgetJob();
            return true;
        }
        turnParked(pending);
        return false;
    }

    /**
     * In front of you again, with a turn that was running when you left.
     * Picked up on the bubble already on the screen: a second one under it
     * reads as the question having been asked twice.
     */
    function rejoinTurn() {
        if (!apiKey() || turnBusy || turnAbort) return;
        const jobId = turnJobId || storedJob();
        if (!jobId) return;
        const pending = turnWait && turnWait.isConnected
            ? turnWait
            : addWaitBubble();
        turnFlight = attachTurn(pending, {
            url: '/secretary/turn/tail',
            body: { job_id: jobId, api_key: apiKey() },
        });
    }

    async function attachTurn(pending, opts) {
        markTurnOpen();
        turnBusy = true;
        userCancel = false;
        turnWait = pending;
        paintTalk();
        const controller = canAbortTurn() ? new AbortController() : null;
        turnAbort = controller;
        let finished = false;
        try {
            let tries = 0;
            while (!finished && tries < 2) {
                tries += 1;
                const h = headers();
                h.Accept = 'text/event-stream';
                const resp = await fetch(opts.url, {
                    method: 'POST',
                    headers: h,
                    signal: controller ? controller.signal : undefined,
                    body: JSON.stringify(opts.body),
                });
                const ctype = (resp.headers.get('content-type') || '').toLowerCase();
                if (ctype.indexOf('event-stream') === -1) {
                    const data = await resp.json().catch(function () { return {}; });
                    applyTurnResult(pending, data, resp);
                    finished = true;
                    forgetJob();
                    break;
                }
                await readSse(resp, function (evt) {
                    const ev = evt.event;
                    if (ev === 'meta' && evt.job_id) {
                        turnJobId = evt.job_id;
                        persistJob(turnJobId);
                        watchJob();
                        return;
                    }
                    if (ev === 'status') {
                        const msg = onlyText(evt.message || evt.label);
                        if (msg) setWaitStatus(pending, msg);
                        return;
                    }
                    if (ev === 'cancelled') {
                        fillBubble(
                            pending,
                            t('generation_cancelled', 'Generation cancelled.'),
                        );
                        finished = true;
                        forgetJob();
                        return;
                    }
                    if (ev === 'done' || ev === 'error') {
                        try {
                            applyTurnResult(pending, evt, resp);
                        } finally {
                            finished = true;
                            forgetJob();
                        }
                    }
                });
                if (!finished) {
                    const stands = await settleWaitBubble(pending);
                    if (stands === 'done') {
                        finished = true;
                        break;
                    }
                    const liveId = turnJobId || storedJob();
                    if (liveId) {
                        opts = {
                            url: '/secretary/turn/tail',
                            body: {
                                job_id: liveId,
                                api_key: apiKey(),
                            },
                        };
                    }
                }
            }
            if (!finished) finished = await parkOrFail(pending);
        } catch (err) {
            if (err && err.name === 'AbortError' && userCancel) {
                fillBubble(pending, t('generation_cancelled', 'Generation cancelled.'));
                finished = true;
                forgetJob();
            } else if (!finished) {
                finished = await parkOrFail(pending);
            }
        } finally {
            if (turnAbort === controller) turnAbort = null;
            if (finished && turnWait === pending) turnWait = null;
            turnBusy = false;
            if (finished) markTurnClosed();
            paintTalk();
        }
    }

    async function sendTurn(text, replaced) {
        const payload = onlyText(text).trim();
        if (!payload) return;
        if (!apiKey()) {
            els.keyStatus.textContent = t('need_key', 'Paste an API key or a temporary PIN first.');
            openDrawer();
            markTurnClosed();
            return;
        }
        if (turnBusy || turnAbort) return;
        markTurnOpen();
        armPush();
        lastAsked = payload;
        // The tap was the subject of this sentence and goes with it. Asked,
        // it is spent: no bar left over pretending something is pending.
        const refs = markedRefs();
        dropMarks();
        if (replaced) {
            const users = els.log.querySelectorAll('li.user .said');
            const said = users[users.length - 1];
            if (said) said.textContent = payload;
            else addBubble('user', payload);
        } else {
            addBubble('user', payload);
        }
        const pending = addWaitBubble();
        try {
            const body = {
                message: payload,
                replace: !!replaced,
                session_id: localStorage.getItem(SID) || null,
                api_key: apiKey(),
                refs: refs,
            };
            const resp = await fetch('/secretary/turn', {
                method: 'POST',
                headers: headers(),
                body: JSON.stringify(body),
            });
            const data = await resp.json().catch(function () { return {}; });
            if (data.session_id) localStorage.setItem(SID, String(data.session_id));
            if (data.job_id) {
                turnJobId = data.job_id;
                persistJob(data.job_id);
                watchJob();
                await attachTurn(pending, {
                    url: '/secretary/turn/tail',
                    body: {
                        job_id: data.job_id,
                        api_key: apiKey(),
                    },
                });
                return;
            }
            applyTurnResult(pending, data, resp);
            forgetJob();
            markTurnClosed();
        } catch (err) {
            if (!storedJob()) {
                fillBubble(pending, t('network_error', 'Network error'));
                markTurnClosed();
            }
        }
    }

    function muteListen() {
        if (!recorder && !recognizing) return;
        abortRecord();
    }

    function speak(text) {
        text = onlyText(text);
        rememberSpoken(text);
        playText = lastSpoken;
        if (!appInFront()) return;
        if (!speakOut()) return;
        muteListen();
        resetSpeechPos();
        speakGen += 1;
        speakPiece(true);
    }

    function speakDone() {
        if (holdPause) {
            replayState = 'paused';
            paintReplay();
            return;
        }
        resetSpeechPos();
        replayState = 'idle';
        paintReplay();
    }

    function speakPiece(fresh) {
        if (!speakOut()) return;
        if (!window.speechSynthesis) return;
        const full = playText || lastSpoken || '';
        const text = full.slice(pieceChar).replace(/^\s+/, '');
        if (!text) {
            speakDone();
            return;
        }
        const skipped = full.length - text.length;
        pieceBase = skipped;
        const gen = speakGen;
        const u = new SpeechSynthesisUtterance(text);
        u.lang = speechLang();
        u.onstart = function () {
            if (gen !== speakGen) return;
            pieceStartedAt = nowMs();
            replayState = 'playing';
            paintReplay();
        };
        u.onboundary = function (ev) {
            if (gen !== speakGen) return;
            if (typeof ev.charIndex !== 'number' || ev.charIndex < 0) return;
            pieceChar = skipped + ev.charIndex;
            const elapsed = (nowMs() - pieceStartedAt) / 1000;
            if (pieceStartedAt && elapsed > 0.25 && ev.charIndex > 4) {
                const rate = ev.charIndex / elapsed;
                if (rate >= 6 && rate <= 22) charsPerSec = rate;
            }
        };
        u.onend = function () {
            if (gen !== speakGen) return;
            if (holdPause) {
                replayState = 'paused';
                paintReplay();
                return;
            }
            speakDone();
        };
        u.onerror = function () {
            if (gen !== speakGen) return;
            if (holdPause) {
                replayState = 'paused';
                paintReplay();
                return;
            }
            speakDone();
        };
        if (fresh) window.speechSynthesis.cancel();
        holdPause = false;
        replayState = 'playing';
        window.speechSynthesis.speak(u);
        paintReplay();
    }

    function paintWhoLine(row, valueEl, raw) {
        const text = onlyText(raw);
        if (valueEl) valueEl.textContent = text;
        if (row) row.hidden = !text;
    }

    function readAppVersion() {
        try {
            return onlyText(window.__secretaryAppVersion);
        } catch (e) {
            return '';
        }
    }

    function shellVersionName() {
        try {
            const app = window.AndroidApp;
            if (app && app.versionName) {
                const name = String(app.versionName() || '').trim();
                if (name) return name;
            }
        } catch (e) { /* not in the shell */ }
        return readAppVersion();
    }

    function shellVersionCode() {
        try {
            const app = window.AndroidApp;
            if (app && app.versionCode) {
                const bridged = Number(app.versionCode());
                if (bridged > 0) return bridged;
            }
        } catch (e) { /* not in the shell */ }
        try {
            const n = Number(window.__secretaryVersionCode);
            return n > 0 ? n : 0;
        } catch (e) {
            return 0;
        }
    }

    /** A shell from a store updates through the store; only the one from Odoo installs its APK. */
    function shellUpdatesItself() {
        try {
            const app = window.AndroidApp;
            if (app && app.updatesItself) return !!app.updatesItself();
        } catch (e) { /* not in the shell */ }
        return true;
    }

    function shellApkKey() {
        try {
            const app = window.AndroidApp;
            if (app && app.apkKey) return String(app.apkKey() || '').trim();
        } catch (e) { /* not in the shell */ }
        return '';
    }

    /**
     * What this phone is, for whoever has to fix it: it goes on its
     * accreditation. Chrome sends ``Android 10; K`` for every phone; the
     * real model and version come from client hints, asked here.
     */
    let deviceAsked = null;
    function deviceFacts() {
        if (deviceAsked) return deviceAsked;
        const agent = navigator.userAgent || '';
        const page = els.verValue ? onlyText(els.verValue.textContent) : '';
        let how = isStandalone() ? 'Installed web app' : 'Browser tab';
        if (shellApp()) {
            const code = shellVersionCode();
            how = 'Android app ' + shellVersionName() + (code ? ' (' + code + ')' : '');
        }
        const facts = {
            app: how + (page ? ' · ' + page : ''),
            screen: Math.round(screen.width || 0) + 'x' + Math.round(screen.height || 0)
                + ' @' + (window.devicePixelRatio || 1),
            lang: navigator.language || '',
        };
        const apple = /\b(iPhone|iPad|iPod)\b.*?OS (\d+[_\d]*)/.exec(agent);
        if (apple) {
            facts.model = apple[1];
            facts.os = 'iOS ' + apple[2].replace(/_/g, '.');
        }
        // The app's WebView still names the phone; Chrome says "K".
        const android = /Android ([\d.]+); ([^;)]+?)(?: Build\/|;|\))/.exec(agent);
        if (android) {
            facts.os = 'Android ' + android[1];
            if (android[2] !== 'K') facts.model = android[2];
        }
        // In this order: a WebView also says Version/4.0, Edge also says Chrome.
        ['EdgA', 'SamsungBrowser', 'Firefox', 'FxiOS', 'CriOS', 'Chrome', 'Version'].some(function (name) {
            const found = new RegExp(name + '/([\\d.]+)').exec(agent);
            if (found) facts.browser = name.replace('Version', 'Safari') + ' ' + found[1];
            return !!found;
        });
        const hints = navigator.userAgentData;
        if (!hints || !hints.getHighEntropyValues) {
            deviceAsked = Promise.resolve(facts);
            return deviceAsked;
        }
        deviceAsked = hints.getHighEntropyValues(['model', 'platformVersion', 'fullVersionList'])
            .then(function (got) {
                if (got.model) facts.model = got.model;
                if (got.platform) facts.os = (got.platform + ' ' + (got.platformVersion || '')).trim();
                const named = (got.fullVersionList || []).filter(function (b) {
                    return !/not.?a.?brand/i.test(b.brand || '');
                });
                const own = named.filter(function (b) { return b.brand !== 'Chromium'; });
                const pick = (own.length ? own : named)[0];
                if (pick) facts.browser = pick.brand + ' ' + pick.version;
                return facts;
            })
            .catch(function () { return facts; });
        return deviceAsked;
    }

    function pageToken(brand) {
        if (!brand || brand.status !== 'ok') return '';
        // The server names the cache from the walkie files, not from the
        // Odoo module version. A grid bump must not light this button.
        if (brand.shell) return String(brand.shell);
        return String(brand.version || 1);
    }

    /**
     * The page knows which walkie files it was served with. The phone's
     * cache does not tell: the browser renews it behind an open page, and
     * the old page would then pass for the new one.
     */
    function pageIsStale(remote) {
        const mine = String(window.__secretaryShell || '');
        return !!(mine && remote && mine !== remote);
    }

    function paintLinkButton() {
        const btn = els.reset;
        if (btn) btn.classList.toggle('is-offline', !!(phoneDown() || linkDown));
        paintFlavourLink();
    }

    function onSecretaryLink() {
        if (phoneDown()) linkDown = true;
        else linkDown = false;
        paintLinkButton();
        if (linkDown) return;
        resendWaiting();
        checkAppUpdate();
    }
    window.__secretaryOnLink = onSecretaryLink;

    function paintAppUpdate(newer) {
        const btn = els.appUpdate;
        if (!btn) return;
        btn.hidden = false;
        btn.dataset.offer = newer ? '1' : '';
        btn.textContent = newer
            ? t('app_update', "There's a new version.")
            : t('app_uptodate', "You're up to date.");
        if (els.reset) els.reset.classList.toggle('is-due', !!newer);
    }

    function checkAppUpdate() {
        const mine = shellVersionCode();
        const key = shellApkKey();
        const versionUrl = '/secretary/android/version'
            + (key ? '?key=' + encodeURIComponent(key) : '');
        const version = fetch(versionUrl, { cache: 'no-store' })
            .then(function (resp) { return resp.json(); })
            .catch(function () { return null; });
        const brand = fetch('/secretary/pwa/branding', { cache: 'no-store' })
            .then(function (resp) { return resp.json(); })
            .catch(function () { return null; });
        Promise.all([version, brand]).then(function (parts) {
            const remoteApk = Number(parts[0] && parts[0].versionCode) || 0;
            const token = pageToken(parts[1]);
            const apkNewer = !!(mine && remoteApk > mine && shellUpdatesItself());
            const pageNewer = pageIsStale(token);
            const newer = apkNewer || pageNewer;
            if (els.appUpdate) {
                els.appUpdate.dataset.apk = apkNewer ? '1' : '';
                els.appUpdate.dataset.page = pageNewer ? '1' : '';
            }
            paintAppUpdate(newer);
            if (parts[1] && parts[1].status === 'ok') {
                branding.talk_beat_seconds = parts[1].talk_beat_seconds;
                applyTalkBeat();
            }
            notePhone(
                shownPwa(parts[1]),
                mine,
                shellVersionName(),
            );
        }).catch(function () { /* the next look asks again */ });
    }

    /** The module version of the open page: the drawer and the list of phones. */
    function shownPwa(brand) {
        const module = String((brand && brand.module_version) || '').trim();
        if (!pageIsStale(pageToken(brand))) return module;
        return String(window.__secretaryModule || '').trim() || module;
    }

    function deviceNow() {
        let id = '';
        let model = '';
        let hardware = false;
        try {
            const app = window.AndroidApp;
            if (app && app.deviceId) {
                id = String(app.deviceId() || '').trim();
                hardware = !!id;
                if (app.deviceModel) model = String(app.deviceModel() || '').trim();
            }
        } catch (e) { /* the page is not in the shell */ }
        if (!id) {
            try {
                id = localStorage.getItem('secretary_device') || '';
                if (!id) {
                    id = 'web-' + Math.random().toString(36).slice(2)
                        + Date.now().toString(36);
                    localStorage.setItem('secretary_device', id);
                }
            } catch (e) {
                id = '';
            }
        }
        return { id: id, model: model, hardware: hardware };
    }

    function notePhone(shell, apk, apkName) {
        const device = deviceNow();
        if (!device.id || !apiKey()) return;
        postJson('/secretary/phone/seen', {
            device: device.id,
            model: device.model,
            shell: shell || '',
            apk: apk || 0,
            apk_name: apkName || '',
            apk_key: shellApkKey(),
            hardware: device.hardware,
        }).catch(function () { /* the next open says it again */ });
    }

    function offerAppUpdate() {
        const btn = els.appUpdate;
        const apk = btn && btn.dataset.apk === '1';
        const page = btn && btn.dataset.page === '1';
        if (apk) {
            try {
                const bridge = window.AndroidApp || AndroidApp;
                bridge.installUpdate();
                return;
            } catch (e) { /* the page can still refresh */ }
        }
        if (page) {
            askConfirm(t('update_confirm', 'Update the app?'), updateApp);
            return;
        }
        checkAppUpdate();
    }

    function paintWho(data) {
        const card = data || {};
        paintWhoLine(els.whoUser, els.whoUserValue, card.user_name);
        paintWhoLine(els.whoEmail, els.whoEmailValue, card.user_email);
    }

    async function loadBranding() {
        try {
            const opts = { cache: 'no-store' };
            if (apiKey()) opts.headers = headers();
            const resp = await fetch('/secretary/pwa/branding', opts);
            const data = await resp.json();
            if (data.status === 'ok') branding = data;
        } catch (e) { /* keep default */ }
        brandingReady = true;
        if (branding.lang) document.documentElement.lang = branding.lang.replace('_', '-');
        const oneLine = (branding.short_name || branding.name || '').replace(
            /\s+/g, ' ',
        ).trim();
        els.title.textContent = oneLine;
        els.heading.textContent = branding.name;
        paintWhoLine(els.urlRow, els.host, branding.host);
        const moduleVer = onlyText(shownPwa(branding))
            || (els.verValue ? onlyText(els.verValue.textContent) : '');
        paintWhoLine(els.verRow, els.verValue, moduleVer);
        paintWhoLine(els.appRow, els.appValue, readAppVersion());
        paintChangeUrl();
        paintWho(branding);
        applyFlavour(branding);
        applyPrefs(branding);
        applyTalkBeat();
        const ver = branding.version || 1;
        const icon = branding.icon_192 || ('/secretary/pwa/icon-192?v=' + ver);
        els.icon.src = icon;
        els.apple.href = icon;
        applyUi();
        if (els.installTitle) {
            els.installTitle.textContent = t('install_named', 'Install %s').replace(
                '%s', oneLine,
            );
        }
        paintGate();
    }

    function vapidToBytes(text) {
        const rawText = onlyText(text).trim();
        if (!rawText) return null;
        const pad = '='.repeat((4 - rawText.length % 4) % 4);
        const b64 = (rawText + pad).replace(/-/g, '+').replace(/_/g, '/');
        try {
            const raw = atob(b64);
            const out = new Uint8Array(raw.length);
            for (let i = 0; i < raw.length; i += 1) out[i] = raw.charCodeAt(i);
            return out;
        } catch (e) {
            return null;
        }
    }

    function subscribePush() {
        const vapid = vapidToBytes(branding.vapid_public);
        if (!vapid || !apiKey()) return;
        if (!('serviceWorker' in navigator) || !('PushManager' in window)) return;
        if (typeof Notification === 'undefined') return;
        if (Notification.permission !== 'granted') return;
        navigator.serviceWorker.ready.then(function (reg) {
            if (!reg.pushManager) return null;
            return reg.pushManager.subscribe({
                userVisibleOnly: true,
                applicationServerKey: vapid,
            });
        }).then(function (sub) {
            if (!sub) return;
            const raw = sub.toJSON();
            const keys = raw.keys || {};
            return postJson('/secretary/push/subscribe', {
                endpoint: raw.endpoint,
                p256dh: keys.p256dh,
                auth: keys.auth,
            });
        }).then(function (data) {
            if (data && data.status === 'ok') pushReady = true;
        }).catch(function () { /* this phone cannot subscribe */ });
    }

    function armPush() {
        if (typeof Notification === 'undefined') return;
        if (Notification.permission === 'granted') {
            subscribePush();
            return;
        }
        if (Notification.permission !== 'default') return;
        Notification.requestPermission().then(function (perm) {
            if (perm === 'granted') subscribePush();
        });
    }

    function tellSw(data) {
        if (!navigator.serviceWorker) return;
        const ctl = navigator.serviceWorker.controller;
        if (ctl) {
            ctl.postMessage(data);
            return;
        }
        navigator.serviceWorker.ready.then(function (reg) {
            if (reg.active) reg.active.postMessage(data);
        }).catch(function () { /* no sw */ });
    }

    function watchJob() {
        const id = turnJobId || storedJob();
        if (!id || !apiKey()) return;
        persistJob(id);
        tellSw({
            type: 'job-watch',
            job_id: id,
            api_key: apiKey(),
            title: branding.name || 'Secretary',
            sound: cueUri('note'),
        });
    }

    function noteJobAway() {
        dropReadyCue();
        haltSpeech();
        watchJob();
    }

    function readPocket() {
        try {
            const raw = localStorage.getItem(POCKET);
            const data = raw ? JSON.parse(raw) : null;
            return data && typeof data === 'object' ? data : {};
        } catch (e) {
            return {};
        }
    }

    function writePocket(pocket) {
        try {
            localStorage.setItem(POCKET, JSON.stringify(pocket));
        } catch (e) {
            try {
                const slim = pocket || {};
                slim.threads = {};
                localStorage.setItem(POCKET, JSON.stringify(slim));
            } catch (err) { /* the door still paints from memory */ }
        }
    }

    function stripPocket(value) {
        if (typeof value === 'string') {
            if (value.indexOf('data:') === 0) return '';
            return value.replace(/data:[^"'\s)]+/g, '');
        }
        if (!value || typeof value !== 'object') return value;
        if (Array.isArray(value)) return value.map(stripPocket);
        const out = {};
        Object.keys(value).forEach(function (key) {
            out[key] = stripPocket(value[key]);
        });
        return out;
    }

    function rememberSession(data) {
        const pocket = readPocket();
        pocket.door = {
            drafts: data.drafts || [],
            captures: data.captures || [],
            calendar: !!data.calendar,
            ui: data.ui || null,
            lang: data.lang || '',
            csv: data.csv || null,
            user_name: data.user_name || '',
            user_email: data.user_email || '',
            name: data.name || '',
        };
        const id = String(data.session_id || '');
        if (id) {
            pocket.threads = pocket.threads || {};
            pocket.threads[id] = stripPocket({
                session_id: data.session_id,
                name: data.name || '',
                messages: data.messages || [],
                draft: data.draft || null,
                listing: data.listing || null,
                pending: data.pending || [],
            });
        }
        writePocket(pocket);
    }

    function rememberList(rows) {
        const pocket = readPocket();
        pocket.list = rows || [];
        writePocket(pocket);
    }

    function pocketList() {
        const pocket = readPocket();
        return pocket.list || [];
    }

    function rememberCalendar(data) {
        const pocket = readPocket();
        pocket.calendar = {
            html: data.html || '',
            empty: data.empty || '',
            key: data.key || '',
        };
        writePocket(pocket);
    }

    /** Messages already stored, into whatever els.log points at. */
    function paintStoredMessages(rows) {
        (rows || []).forEach(function (m) {
            try {
                if (m.trace) {
                    paintTrace({
                        text: m.content,
                        lines: m.trace.lines,
                        record: m.trace.record,
                        title: m.trace.title,
                        timestamp: m.timestamp,
                    });
                    return;
                }
                if (m.table && m.table.html) {
                    paintListResult(m.table.html, m.table);
                    return;
                }
                if (m.batch && m.batch.id) {
                    restoreBatch(m.batch.id, m.batch.kind);
                    return;
                }
                const body = onlyText(m.content);
                if (m.role && body) {
                    addBubble(
                        m.role,
                        body,
                        m.role === 'assistant' && body.indexOf('<') !== -1,
                    );
                }
            } catch (paintErr) { /* this card stays out; the next one still paints */ }
        });
    }

    /**
     * Last door and, when asked, the open thread. Returns true when there
     * was something to put back. A half-said card is read-only.
     */
    function paintPocket(withCard) {
        const pocket = readPocket();
        const door = pocket.door;
        const id = currentSessionId();
        const thread = id && pocket.threads && pocket.threads[id];
        if (!door && !thread) return false;
        if (door) {
            draftKinds = door.drafts || [];
            captureKinds = door.captures || [];
            hasCalendar = !!door.calendar;
            applyLocale(door);
            paintWho(door);
            if (thread && thread.name) paintSessionName(thread.name);
            else if (door.name) paintSessionName(door.name);
            paintFab();
        }
        if (thread && els.log && !els.log.childNodes.length) {
            paintStoredMessages(thread.messages || []);
            setPendingCards(thread.pending || []);
            scrollThread();
        }
        if (withCard && thread && thread.draft && !draft) {
            showDraft(thread.draft);
            if (draft) {
                draft.readonly = true;
                paintDraft();
            }
        }
        if (withCard && thread && thread.listing && !listDraft) {
            showList(thread.listing);
            if (listDraft) listDraft.readonly = true;
        }
        return true;
    }

    async function loadSession(keyPin) {
        if (!apiKey()) {
            lastDoor = { ok: false, reason: 'need_key' };
            paintWho({});
            return false;
        }
        const gen = (sessionLoadGen += 1);
        let asked = '';
        try { asked = localStorage.getItem(SID) || ''; } catch (e) { /* ignore */ }
        let data = {};
        try {
            const body = {
                api_key: apiKey(),
                session_id: asked || null,
            };
            if (keyPin) {
                body.key_pin = keyPin;
            }
            try { body.device = await deviceFacts(); } catch (e) { /* not said */ }
            const resp = await fetch('/secretary/session', {
                method: 'POST',
                headers: headers(),
                cache: 'no-store',
                body: JSON.stringify(body),
            });
            data = await resp.json().catch(function () { return {}; });
            if (gen !== sessionLoadGen) return 'stale';
            if (data.error === 'session_missing') {
                // The stored thread is gone. Keeping the id paints that
                // word as the answer and never shows the round button.
                try { localStorage.removeItem(SID); } catch (e) { /* ignore */ }
                paintFab();
                if (!loadSession.recovering) {
                    loadSession.recovering = true;
                    try {
                        return await loadSession(keyPin);
                    } finally {
                        loadSession.recovering = false;
                    }
                }
                return 'kept';
            }
            if (data.status === 'pin' && data.api_key && !keyPin) {
                const typed = apiKey();
                try {
                    localStorage.setItem(KEY, String(data.api_key));
                } catch (e) {
                    lastDoor = { ok: false, reason: 'error' };
                    return false;
                }
                paintKeyField();
                return loadSession(typed);
            }
            if (data.error === 'pin_blocked' || data.error === 'pin_no_desk'
                || data.error === 'pin_mismatch' || data.error === 'pin_no_key') {
                lastDoor = { ok: false, reason: data.error };
                paintWho({});
                return false;
            }
            if (resp.status === 401 || data.error === 'api_key_required') {
                lastDoor = { ok: false, reason: 'bad_key' };
                paintWho({});
                return false;
            }
            if (!resp.ok || data.status !== 'ok') {
                if (data.error === 'offline') {
                    lastDoor = { ok: false, reason: 'network' };
                    linkDown = true;
                    paintLinkButton();
                    if (paintPocket(true)) return 'kept';
                    paintFab();
                    return false;
                }
                lastDoor = {
                    ok: false,
                    reason: 'error',
                    detail: errorText(data, resp),
                };
                return false;
            }
            lastDoor = { ok: true, reason: '' };
            linkDown = false;
        } catch (e) {
            if (gen !== sessionLoadGen) return 'stale';
            lastDoor = { ok: false, reason: 'network' };
            linkDown = true;
            paintLinkButton();
            if (paintPocket(true)) return 'kept';
            paintFab();
            return false;
        }
        if (gen !== sessionLoadGen) return 'stale';
        rememberSession(data);
        if (data.session_id) localStorage.setItem(SID, String(data.session_id));
        paintSessionName(data.name);
        paintWho(data);
        applyFlavour(data);
        applyPrefs(data);
        draftKinds = data.drafts || [];
        captureKinds = data.captures || [];
        hasCalendar = !!data.calendar;
        lastRecord = data.last_record || null;
        paintFab();
        applyLocale(data);
        if (els.log) {
            const live = els.log;
            const scratch = document.createElement(live.tagName);
            scratch.className = live.className;
            els.log = scratch;
            let painted = false;
            try {
                paintStoredMessages(data.messages);
                painted = scratch.childNodes.length > 0 || !(data.messages || []).length;
            } finally {
                els.log = live;
            }
            if (gen !== sessionLoadGen) return 'stale';
            if (painted && (scratch.childNodes.length || !live.childNodes.length)) {
                // A pile opened while /session was still in the air is not
                // in the reply yet. Keep that card; the thread will name it
                // on the next look.
                const keep = [];
                live.querySelectorAll('.batch-card').forEach(function (li) {
                    const id = li.dataset.batch;
                    if (id && scratch.querySelector('.batch-card[data-batch="' + id + '"]')) {
                        return;
                    }
                    keep.push(li);
                });
                while (live.firstChild) live.removeChild(live.firstChild);
                while (scratch.firstChild) live.appendChild(scratch.firstChild);
                keep.forEach(function (li) { live.appendChild(li); });
                scrollThread();
                refreshBatches();
            }
        }
        lastSpoken = '';
        lastAsked = '';
        replayState = 'idle';
        resetSpeechPos();
        const rows = data.messages || [];
        for (let i = rows.length - 1; i >= 0; i -= 1) {
            if (rows[i].role !== 'assistant') continue;
            const spoken = spokenFromRow(rows[i]);
            if (spoken) {
                lastSpoken = spoken;
                break;
            }
        }
        // The thread already holds what was asked, so a cold start can
        // still repeat it against a mark.
        for (let i = rows.length - 1; i >= 0; i -= 1) {
            if (rows[i].role !== 'user') continue;
            const said = onlyText(rows[i].content).trim();
            if (said) {
                lastAsked = said;
                break;
            }
        }
        paintReplay();
        setPendingCards(data.pending || []);
        takeAccreditation(data.accreditation);
        if (data.job && data.job.id) {
            persistJob(data.job.id);
            turnJobId = data.job.id;
            watchJob();
            if (!turnBusy) {
                const pending = addWaitBubble();
                if (data.job.status_text) {
                    setWaitStatus(pending, data.job.status_text);
                }
                turnFlight = attachTurn(pending, {
                    url: '/secretary/turn/tail',
                    body: {
                        job_id: data.job.id,
                        api_key: apiKey(),
                    },
                });
            }
        } else if (!turnBusy) {
            forgetJob();
        }
        // The card being dictated comes down the same pipe as the turn
        // being thought, so a cold start puts both back at once.
        if (data.draft && draft && draft.readonly) closeDraft(true);
        if (data.draft && !draft) {
            showDraft(data.draft);
        }
        if (data.listing && !listDraft) {
            showList(data.listing);
            if (listDraft) {
                const kept = document.querySelectorAll(
                    '.list-kept[data-key="' + listDraft.key + '"]',
                );
                const last = kept.length ? kept[kept.length - 1] : null;
                if (last) {
                    listDraft.tableId = last.dataset.table || '';
                    const born = document.getElementById('list-filter');
                    if (born && born !== last) born.remove();
                    paintListFilter();
                }
                if (draft) {
                    listDraft.held = true;
                    paintListFilter();
                }
            }
        }
        subscribePush();
        return true;
    }

    async function clearChat() {
        lastSpoken = '';
        haltSpeech();
        dismissFloat();
        showLive('');
        dropMarks();
        if (draft) closeDraft(true);
        if (listDraft) closeList(true);
        if (!apiKey()) {
            if (els.log) els.log.innerHTML = '';
            return;
        }
        try {
            const cleared = await postJson('/secretary/session', {
                session_id: currentSessionId() || null,
                action: 'clear',
            });
            if (cleared && cleared.session_id) {
                localStorage.setItem(SID, String(cleared.session_id));
            }
        } catch (e) { /* still wipe the screen */ }
        if (els.log) els.log.innerHTML = '';
        await loadSession();
    }

    on(els.speak, 'click', function () {
        setSpeakOut(!speakOut());
    });
    on(els.replayPlay, 'click', replayPlay);
    on(els.replayPause, 'click', replayPause);
    on(els.replayStop, 'click', haltSpeech);
    on(els.clear, 'click', function () {
        askConfirm(t('clear_confirm', 'Clear this chat?'), clearChat);
    });
    on(els.menu, 'click', openDrawer);
    on(els.flavour, 'click', toggleFlavour);
    on(els.fabMain, 'click', function (ev) {
        ev.stopPropagation();
        if (cardWaiting()) return;
        setFabOpen(!els.fab.classList.contains('is-open'));
    });
    on(els.back, 'click', function (ev) {
        ev.stopPropagation();
        goBack();
    });
    // Anywhere else is «not this»: the menu goes away without eating the tap.
    on(document, 'click', function (ev) {
        const link = ev.target && ev.target.closest && ev.target.closest('a[href]');
        if (link && (phoneDown() || linkDown)) {
            const href = link.getAttribute('href') || '';
            if (href && href.charAt(0) !== '#') {
                ev.preventDefault();
                sayOffline();
                return;
            }
        }
        if (!els.fab || !els.fab.classList.contains('is-open')) return;
        if (els.fab.contains(ev.target)) return;
        setFabOpen(false);
    });
    on(els.backdrop, 'click', cancelKey);
    on(els.acceptDrawer, 'click', acceptDrawer);
    on(els.cancelDoor, 'click', cancelDoor);
    on(els.pinBackdrop, 'click', cancelDoor);
    try { history.replaceState({ secretary: 'app' }, ''); } catch (e) { /* old webview */ }
    window.addEventListener('popstate', onPopState);
    paintBack();
    on(els.edge, 'pointerdown', function (ev) {
        onDrawerPointerDown(ev, 'open');
    });
    on(els.drawer, 'pointerdown', function (ev) {
        if (!drawerOpen && !els.drawer.classList.contains('is-dragging')) return;
        onDrawerPointerDown(ev, 'close');
    });
    window.addEventListener('pointermove', onDrawerPointerMove);
    window.addEventListener('pointerup', onDrawerPointerUp);
    window.addEventListener('pointercancel', onDrawerPointerUp);
    on(els.acceptKey, 'click', acceptKey);
    on(els.cancelKey, 'click', cancelKey);
    on(els.changeKey, 'click', changeKey);
    on(els.changeUrl, 'click', changeUrl);
    paintChangeUrl();
    on(els.apiKey, 'keydown', function (ev) {
        if (ev.key === 'Enter') {
            ev.preventDefault();
            acceptKey();
        }
    });
    if (els.apiKey) {
        paintKeyField();
        on(els.apiKey, 'focus', function () {
            els.apiKey.removeAttribute('readonly');
        });
    }
    keyLocked = false;
    paintSpeak();
    bindSounds();
    paintGate();
    if (navigator.serviceWorker) {
        navigator.serviceWorker.addEventListener('message', function (ev) {
            const data = ev.data || {};
            if (data.type !== 'play-note') return;
            tellPocket(t('reply_ready', 'Reply ready.'));
        });
    }
    on(document, 'visibilitychange', function () {
        if (document.hidden || document.visibilityState === 'hidden') {
            noteJobAway();
            return;
        }
        rejoinTurn();
        nudgeAudio();
        refreshDraft();
        refreshBatches();
        resendWaiting();
        loadBranding();
        // An app left open is not loaded again: it asks here, or never.
        checkAppUpdate();
        // Approved in Odoo meanwhile: the card leaves the tray.
        loadPending();
        // Accredited in Odoo meanwhile: the padlock goes.
        if (phoneLocked()) refreshAccreditation();
    });
    on(window, 'pagehide', noteJobAway);
    on(window, 'pageshow', function (ev) {
        if (ev && ev.persisted && storedJob() && !turnBusy && apiKey()) {
            loadSession();
        }
    });

    function ignoreSelect(ev) {
        ev.preventDefault();
    }
    on(els.talk, 'selectstart', ignoreSelect);
    on(els.talk, 'dragstart', ignoreSelect);
    on(els.talk, 'contextmenu', ignoreSelect);
    function dropTalkCapture(ev) {
        if (!ev || !els.talk || !els.talk.releasePointerCapture) return;
        if (ev.pointerId == null) return;
        try { els.talk.releasePointerCapture(ev.pointerId); } catch (e) { /* old webview */ }
    }

    function releaseTalk(ev) {
        dropTalkCapture(ev);
        if (!holding) return;
        const captured = recognizing && recorder && recorder.state === 'recording';
        stopListen();
        if (captured) captureCue();
    }

    on(els.talk, 'pointerdown', function (ev) {
        ev.preventDefault();
        ev.stopPropagation();
        if (recognizing || transcribing) return;
        if (turnBusy || turnAbort) return;
        if (phoneWorking()) return;
        if ((draft || listDraft) && (
            phoneDown() || linkDown
            || (draft && draft.readonly)
            || (listDraft && listDraft.readonly)
        )) {
            sayOffline();
            return;
        }
        armPush();
        if (els.talk.setPointerCapture && ev.pointerId != null) {
            try { els.talk.setPointerCapture(ev.pointerId); } catch (e) { /* old webview */ }
        }
        holding = true;
        beginPress();
        haltSpeech();
        cancelWarnSpeech();
        armListen();
    });
    on(els.talk, 'pointerup', releaseTalk);
    on(els.talk, 'pointercancel', releaseTalk);
    on(els.inbox, 'click', function () {
        if (!pendingCards.length) return;
        showInbox();
    });
    on(els.session, 'click', function () {
        showSessions();
    });
    on(els.floatBackdrop, 'click', function () {
        const mode = els.floatLayer && els.floatLayer.getAttribute('data-mode');
        // Not while editing: a tap beside the card would throw the text away.
        if (mode === 'cancel' || mode === 'inbox'
                || mode === 'sessions' || mode === 'pick') dismissFloat();
    });
    if (window.visualViewport) {
        on(window.visualViewport, 'resize', fitKeyboard);
        on(window.visualViewport, 'scroll', fitKeyboard);
    }

    function setInstallStatus(key, fallback) {
        if (!els.installStatus) return;
        els.installStatus.textContent = t(key, fallback);
    }

    function markInstalled() {
        window.__secretaryInstall = null;
        deferredPrompt = null;
        try { sessionStorage.setItem('secretary_installed_here', '1'); } catch (e) { /* ignore */ }
        paintGate();
        try { window.close(); } catch (e) { /* Chrome keeps the tab */ }
    }

    function paintInstall() {
        const ev = takeInstallEvent();
        if (els.install) els.install.disabled = !ev;
    }

    window.addEventListener('beforeinstallprompt', function (e) {
        e.preventDefault();
        window.__secretaryInstall = e;
        deferredPrompt = e;
        wipeIfChromeSeesUninstall();
        paintGate();
        paintInstall();
    });
    window.addEventListener('appinstalled', markInstalled);
    on(els.reset, 'click', function () {
        offerAppUpdate();
    });
    async function updateApp() {
        // The service worker stays. Unregistering it is what the browser
        // reads as "this app was removed", and that path forgets the session.
        try { sessionStorage.setItem('secretary_app_update', '1'); } catch (e) { /* ignore */ }
        if ('caches' in window) {
            try {
                const names = await caches.keys();
                await Promise.all(names.map(function (n) { return caches.delete(n); }));
            } catch (e) { /* ignore */ }
        }
        window.location.reload();
    }
    function takeInstallEvent() {
        return deferredPrompt || window.__secretaryInstall || null;
    }

    function promptInstall() {
        const use = takeInstallEvent();
        if (!use || typeof use.prompt !== 'function') {
            setInstallStatus(
                'install_unavailable',
                'This browser cannot install from the button.',
            );
            return;
        }
        try {
            const shown = use.prompt();
            if (shown && typeof shown.catch === 'function') {
                shown.catch(function () {
                    setInstallStatus(
                        'install_failed',
                        'Installation failed. Reload this page and try again.',
                    );
                });
            }
        } catch (e) {
            setInstallStatus(
                'install_failed',
                'Installation failed. Reload this page and try again.',
            );
            return;
        }
        if (use.userChoice && typeof use.userChoice.then === 'function') {
            use.userChoice.then(function (choice) {
                if (choice && choice.outcome === 'accepted') {
                    markInstalled();
                    return;
                }
                window.__secretaryInstall = null;
                deferredPrompt = null;
                paintInstall();
                setInstallStatus('cancelled', 'Cancelled.');
                paintGate();
            });
        }
    }

    on(els.install, 'click', function () {
        promptInstall();
    });
    if (els.appUpdate) on(els.appUpdate, 'click', offerAppUpdate);
    window.__secretaryCheckApp = function () { checkAppUpdate(); };
    checkAppUpdate();
    paintInstall();
    if (!takeInstallEvent() && navigator.serviceWorker && navigator.serviceWorker.ready) {
        navigator.serviceWorker.ready.then(function () {
            paintInstall();
            if (!takeInstallEvent() && !isStandalone()) {
                setInstallStatus(
                    'install_unavailable',
                    'This browser cannot install from the button.',
                );
            }
        });
    }

    takeLinkPin();
    // A link opened while the app is already up only changes the fragment.
    window.addEventListener('hashchange', function () {
        takeLinkPin();
        paintLinkPin();
        if (isStandalone()) spendLinkPin();
    });
    if (apiKey()) paintPocket(false);
    paintLinkButton();
    loadBranding().then(function () {
        paintGate();
        if (!isStandalone()) return;
        if (spendLinkPin()) return;
        if (!apiKey()) {
            showKey();
            return;
        }
        return loadSession().then(function (ok) {
            if (ok === 'stale') return;
            keyLocked = ok === true || ok === 'kept';
            paintGate();
            if (lastDoor.reason === 'network') {
                paintLinkButton();
                return;
            }
            if (ok === true || ok === 'kept') {
                if (ok === true) askAndroidPermissions();
                return loadPending();
            }
            showKey();
        });
    });
}());
