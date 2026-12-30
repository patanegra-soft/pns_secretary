# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2025-2026 Patanegra Soft <https://patanegra.com>
"""PWA chrome labels. English source; Spanish lives in the .po."""

import re

from odoo import _

#: A word in braces that nothing filled in. Better the reference than a
#: sentence with `{sequence_code}` sitting in the middle of it.
_BRACED = re.compile(r'\{[a-z0-9_]+\}', re.IGNORECASE)


def pwa_lang(env, httprequest=None, user=None):
    """Language the phone should see.

    The MCP user of the API key wins (UI + speech language). Without that
    user (public branding before the door), browser then company among
    installed languages.
    """
    Lang = env['res.lang'].sudo()
    try:
        installed = [code for code, _name in Lang.get_installed()]
    except Exception:
        installed = [env.lang] if env.lang else []
    if user is not None:
        try:
            user_lang = (user.sudo().lang or '').strip()
        except Exception:
            user_lang = ''
        if user_lang and (not installed or user_lang in installed):
            return user_lang
    if user is None and httprequest is not None and installed:
        try:
            match = httprequest.accept_languages.best_match(installed)
            if match:
                return match
        except Exception:
            pass
    company_lang = env.company.sudo().partner_id.lang
    if company_lang and (not installed or company_lang in installed):
        return company_lang
    return env.lang or (installed[0] if installed else 'en_US')


def _code(env, source):
    if hasattr(env, '_') and callable(env._):
        try:
            return env._(source)
        except Exception:
            pass
    lang = env.context.get('lang') or getattr(env, 'lang', None)
    if lang and 'ir.translation' in env:
        found = env['ir.translation'].sudo()._get_source(
            None, 'code', lang, source,
        )
        if found:
            return found
    return source


def _mark_pwa_ui():
    """xgettext markers. Runtime reads the English keys in ``pwa_ui_labels``."""
    _('Menu')
    _('Update app')
    _('Update the app?')
    _('No connection.')
    _('This needs a connection.')
    _('Waiting for a connection.')
    _('Clear chat')
    _('Clear this chat?')
    _('Install or reinstall')
    _('Install %s')
    _('Installed. Open it from the home screen.')
    _('This browser cannot install from the button.')
    _('Installation failed. Reload this page and try again.')
    _('Paste an API key or a temporary PIN.')
    _('Change key')
    _('Change URL')
    _('Microphone is ready.')
    _('Settings')
    _('URL')
    _('PWA version')
    _('APK version')
    _('User')
    _('Email')
    _('Options')
    _('Menu layout')
    _('Fan')
    _('Plain list')
    _('Compact card')
    _('Action icons')
    _('Start talking sound')
    _('Stop talking sound')
    _('Results sound')
    _('Notification sound')
    _('Created: %s %s')
    _('Updated: %s %s')
    _('API key or temporary PIN')
    _('API key or PIN')
    _('Paste an API key or a temporary PIN first.')
    _('This API key or PIN is not valid.')
    _('This conversation is not on the server. Ask again.')
    _('Too many PIN attempts from this network. Try again later.')
    _('Could not give the key for this PIN. Try again in a moment.')
    _('This PIN no longer matches the API key. Ask for a new PIN.')
    _('This account has no API key yet.')
    _('Accept')
    _('Cancel')
    _('Back')
    _('Install the app and open it. If it asks for the key, paste this PIN.')
    _('Press to talk')
    _('Speak replies')
    _('Do not speak replies')
    _('Play')
    _('Pause')
    _('Stop')
    _('Saved on this device.')
    _('Cleared.')
    _('Clear')
    _('Show the list')
    _('Paste an API key or a temporary PIN first.')
    _('This API key or PIN is not valid.')
    _('This browser cannot record audio.')
    _('Transcribing…')
    _('This provider cannot transcribe audio.')
    _('Yes')
    _('No')
    _('Confirming…')
    _('Done.')
    _('Cancelled.')
    _('Network error')
    _('Error')
    _('Listening…')
    _('No speech heard.')
    _('Microphone access is required.')
    _('Speech error.')
    _('Thinking…')
    _('Generation cancelled.')
    _('Reply ready.')
    _('Cancel generation?')
    _('The response in progress will be stopped. Any text received so far may be kept in the chat.')
    _('Yes, cancel')
    _('Keep waiting')
    _('Pending authorizations')
    # Both chips live in a bar the width of a phone: three letters each, with
    # the whole word in the label a long press shows.
    _('Aut')
    _('Ses')
    _('No pending authorizations.')
    _('All')
    _('None')
    _('Invert')
    _('Accepted: %s')
    _('Cancelled: %s')
    _('Reject the marked plans?')
    _('This can throw away several minutes of notes already turned into plans.')
    _('Yes, reject')
    _('Keep them')
    _('Mark at least one.')
    # Noise does not spell proper nouns, so what was said can be typed again.
    _('Edit what I said')
    _('Edit and send')
    _('Send')
    # The badge next to the hamburger: which of the two apps this is.
    _('With AI')
    _('Without AI')
    # The three jobs of the floating button. These are the walkie's own
    # words and the same for every kind: what the record is called comes
    # from the server, what is being done to it does not.
    _('Create')
    _('Change')
    _('List')
    _('Tools')
    _('Map')
    _('Calendar')
    _('Nothing on the calendar in the next 30 days.')
    _('Calendar is not installed.')
    _('Event')
    _('Summary for billing. There is no purchase ticket; these facts come from the payment slip.')
    _('Reading…')
    _('Sending…')
    _('Did not arrive.')
    _('Cancel this send?')
    _('Could not be read.')
    _('Reading cancelled.')
    _('Cancel this reading?')
    _('Voice note')
    _('Take a new photo')
    _('Turn clockwise')
    _('Turn counter-clockwise')
    _('Read the marked photos again?')
    _('Delete the marked photos?')
    _('Delete this voice note?')
    _('Unlink')
    _('What do you want to do?')
    _('Payments are waiting to be linked. Drag the card icon onto the expense.')
    _('Sent.')
    _('Could not send.')
    _('Nothing to send.')
    _('Select photos and press Share again.')
    _('Select photos and press Reread again.')
    _('Select photos and press Delete again.')
    _('Select photos and press Clear note again.')
    _('Delete the marked voice notes?')
    _('Tap the microphone again to cancel.')
    _('Add photos')
    _('Note')
    _('Select at least one photo.')
    _("You're up to date.")
    _("There's a new version.")
    # The record dictated from the floating button. The button itself is
    # named by the kinds behind it, in the words the server sent.
    _('%s, say the following:')
    _('Placing what you said…')
    _('That is everything. Creating it…')
    _('It could not be created. Try again.')
    _('Nothing changed.')
    _('I could not place that. Say it another way.')
    _('Still to say: %s')
    _('Some fields are still needed to finish.')
    _('Card complete: modify or validate.')
    _('Cancel this card?')
    _('Nothing found by that name.')
    _('There are more. Say another word to narrow it down.')
    _('There are more than %s records. Refine the search.')
    _('%s rows')
    _('Not available')
    _('Sessions')
    _('New session')
    _('Delete this session?')
    _('Yes, delete')
    _('Keep it')
    _('Choose one')
    _('Refine this search')
    _('Share')
    _('Text')
    _('JSON')
    _('PDF')
    _('Approve in Odoo')
    _('Not accredited: tap to see the code')
    _('This phone is not accredited yet')
    _(
        'Until an AI administrator accredits it, it asks the AI, takes notes and photos '
        'and prepares cards, but it does not accept changes or send anything to Odoo. '
        'Ask for it with this code (Odoo, Approving devices):'
    )
    _('Close')
    _('Check again')
    _('Not accredited yet.')
    _('This phone is accredited.')


def pwa_ui_labels(env, httprequest=None, user=None):
    _mark_pwa_ui()
    lang = pwa_lang(env, httprequest, user=user)
    ctx_env = env(context=dict(env.context, lang=lang))
    english = {
        'menu': 'Menu',
        'update_app': 'Update app',
        'update_confirm': 'Update the app?',
        'clear_chat': 'Clear chat',
        'clear_confirm': 'Clear this chat?',
        'install': 'Install or reinstall',
        'install_named': 'Install %s',
        'installed': 'Installed. Open it from the home screen.',
        'install_unavailable': 'This browser cannot install from the button.',
        'install_failed': (
            'Installation failed. Reload this page and try again.'
        ),
        'key_lead': 'Paste an API key or a temporary PIN.',
        'change_key': 'Change key',
        'change_url': 'Change URL',
        'mic_ready': 'Microphone is ready.',
        'settings': 'Settings',
        'url': 'URL',
        'version': 'PWA version',
        'app': 'APK version',
        'user': 'User',
        'email': 'Email',
        'sounds': 'Options',
        'fab_layout': 'Menu layout',
        'fab_layout_fan': 'Fan',
        'fab_layout_list': 'Plain list',
        'card_compact': 'Compact card',
        'icon_px': 'Action icons',
        'sound_down': 'Start talking sound',
        'sound_up': 'Stop talking sound',
        'sound_ready': 'Results sound',
        'sound_note': 'Notification sound',
        'key_label': 'API key or temporary PIN',
        'key_placeholder': 'API key or PIN',
        'accept': 'Accept',
        'cancel': 'Cancel',
        'back': 'Back',
        'link_pin_hint': (
            'Install the app and open it. If it asks for the key, '
            'paste this PIN.'
        ),
        'hold_to_talk': 'Press to talk',
        'talk_off_mode': 'Not available',
        'draft_head_new': 'New %s',
        'draft_head_edit': 'Edit %s',
        'draft_placing': 'Placing what you said…',
        'draft_making': 'That is everything. Creating it…',
        'draft_saving': 'That is it. Saving…',
        'draft_failed': 'It could not be created. Try again.',
        'draft_unchanged': 'Nothing changed.',
        'draft_unplaced': 'I could not place that. Say it another way.',
        'draft_owed': 'Still to say: %s',
        'draft_owed_more': 'Some fields are still needed to finish.',
        'draft_which': 'Which one? Say who it is for.',
        'draft_looking': 'Looking for it…',
        'draft_nofind': 'Nothing came up. Say it another way.',
        'draft_sent': 'Card complete: modify or validate.',
        'draft_none': 'Nothing found by that name.',
        'draft_more': 'There are more. Say another word to narrow it down.',
        'draft_over_limit': 'There are more than %s records. Refine the search.',
        'list_rows': '%s rows',
        'list_refine': 'Refine this search',
        'share': 'Share',
        'share_txt': 'Text',
        'share_json': 'JSON',
        'share_pdf': 'PDF',
        'draft_or_say': 'Or say it out loud.',
        'draft_proposed': 'proposed',
        'speak_on': 'Speak replies',
        'speak_off': 'Do not speak replies',
        'flavour_ai': 'With AI',
        'flavour_plain': 'Without AI',
        'fab_make': 'Create',
        'fab_edit': 'Change',
        'fab_list': 'List',
        'fab_tools': 'Tools',
        'fab_where': 'Map',
        'fab_cal': 'Calendar',
        'cal_empty': 'Nothing on the calendar in the next 30 days.',
        'batch_reading': 'Reading…',
        'batch_sending': 'Sending…',
        'batch_waiting': 'Waiting for a connection.',
        'batch_not_arrived': 'Did not arrive.',
        'batch_cancel_send': 'Cancel this send?',
        'batch_failed': 'Could not be read.',
        'batch_cancel_done': 'Reading cancelled.',
        'batch_cancel_read': 'Cancel this reading?',
        'batch_note': 'Voice note',
        'batch_reshoot': 'Take a new photo',
        'batch_turn': 'Turn clockwise',
        'batch_turn_ccw': 'Turn counter-clockwise',
        'batch_reread_marked': 'Read the marked photos again?',
        'batch_drop_marked': 'Delete the marked photos?',
        'batch_clear_note': 'Delete this voice note?',
        'batch_unlink': 'Unlink',
        'batch_row_do': 'What do you want to do?',
        'batch_sent': 'Sent.',
        'batch_send_failed': 'Could not send.',
        'batch_send_empty': 'Nothing to send.',
        'batch_pick_share': 'Select photos and press Share again.',
        'batch_pick_reread': 'Select photos and press Reread again.',
        'batch_pick_drop': 'Select photos and press Delete again.',
        'batch_pick_note': 'Select photos and press Clear note again.',
        'batch_clear_notes': 'Delete the marked voice notes?',
        'batch_note_hold': 'Tap the microphone again to cancel.',
        'batch_add': 'Add photos',
        'photo_from': 'Add a photo',
        'photo_camera': 'Camera',
        'photo_gallery': 'Gallery',
        'batch_col_note': 'Note',
        'place': 'Location',
        'batch_need_rows': 'Select at least one photo.',
        'no_connection': 'No connection.',
        'need_link': 'This needs a connection.',
        'app_uptodate': "You're up to date.",
        'app_update': "There's a new version.",
        'play': 'Play',
        'pause': 'Pause',
        'stop': 'Stop',
        'saved': 'Saved on this device.',
        'cleared': 'Cleared.',
        'need_key': 'Paste an API key or a temporary PIN first.',
        'bad_key': 'This API key or PIN is not valid.',
        'session_missing': 'This conversation is not on the server. Ask again.',
        'pin_blocked': 'Too many PIN attempts from this network. Try again later.',
        'pin_no_desk': 'Could not give the key for this PIN. Try again in a moment.',
        'pin_mismatch': 'This PIN no longer matches the API key. Ask for a new PIN.',
        'pin_no_key': 'This account has no API key yet.',
        'no_speech': 'This browser cannot record audio.',
        'transcribing': 'Transcribing…',
        'no_stt': 'This provider cannot transcribe audio.',
        'yes': 'Yes',
        'no': 'No',
        'confirming': 'Confirming…',
        'done': 'Done.',
        'cancelled': 'Cancelled.',
        'network_error': 'Network error',
        'turn_parked': 'Still thinking. It will come back.',
        'error': 'Error',
        'listening': 'Listening…',
        'no_speech_heard': 'No speech heard.',
        'mic_denied': 'Microphone access is required.',
        'speech_error': 'Speech error.',
        'thinking': 'Thinking…',
        'generation_cancelled': 'Generation cancelled.',
        'reply_ready': 'Reply ready.',
        'cancel_generation': 'Cancel generation?',
        'cancel_generation_body': (
            'The response in progress will be stopped. '
            'Any text received so far may be kept in the chat.'
        ),
        'yes_cancel': 'Yes, cancel',
        'keep_waiting': 'Keep waiting',
        'pending_auth': 'Pending authorizations',
        'pending_auth_short': 'Aut',
        'pending_empty': 'No pending authorizations.',
        'approve_in_odoo': 'Approve in Odoo',
        'locked_hint': 'Not accredited: tap to see the code',
        'locked_title': 'This phone is not accredited yet',
        'locked_body': (
            'Until an AI administrator accredits it, it asks the AI, takes notes and photos '
            'and prepares cards, but it does not accept changes or send anything to Odoo. '
            'Ask for it with this code (Odoo, Approving devices):'
        ),
        'locked_close': 'Close',
        'locked_check': 'Check again',
        'locked_still': 'Not accredited yet.',
        'accredited_now': 'This phone is accredited.',
        'select_all': 'All',
        'select_none': 'None',
        'invert': 'Invert',
        'accepted_n': 'Accepted: %s',
        'cancelled_n': 'Cancelled: %s',
        'cancel_plans': 'Reject the marked plans?',
        'cancel_plans_body': (
            'This can throw away several minutes of notes already '
            'turned into plans.'
        ),
        'yes_reject': 'Yes, reject',
        'keep_plans': 'Keep them',
        'no_selection': 'Mark at least one.',
        'edit_said': 'Edit what I said',
        'edit_send': 'Edit and send',
        'send': 'Send',
        'sessions': 'Sessions',
        'sessions_short': 'Ses',
        'new_session': 'New session',
        'delete_session': 'Delete this session?',
        'yes_delete': 'Yes, delete',
        'keep_session': 'Keep it',
        'delete_all_sessions': 'Delete all',
        'delete_all_ask': 'Delete every session? There are %s.',
        'pick_one': 'Choose one',
        'open_record': 'Open in Odoo',
        'leave_card': 'Leave this and open that one?',
        'cancel_card': 'Cancel this card?',
        'clear_field': 'Clear',
        'field_list': 'Show the list',
    }
    return {key: _code(ctx_env, src) for key, src in english.items()}


def draft_done_line(
    env, kind, ref, editing=False, user=None, httprequest=None, record=None,
):
    """One line for the record a script just became.

    Whoever named the record says it whole, because half of what closes it
    is grammar: «Aviso creado», «Oportunidad creada», and no rule the app
    could hold knows which word takes which. Said nowhere, it falls back
    to a sentence that names no gender at all, which reads plainly in any
    of them and is nobody's second language.

    The reference goes in a word in braces, naming the column it is in:
    «Aviso {sequence_code} creado con éxito». Named, because guessing it
    meant reading whichever text column the instance happened to fill in
    first. A sentence still written with ``%s`` keeps working. A column
    that came back empty is dropped, not filled with the record's
    subject: that used to read «Oportunidad ampliación y sustitución…».
    """
    from .placeholders import fill, holds_token

    # Unreadable from here, which leaves a sentence with a hole in the
    # middle of it: «creado con éxito» about nothing in particular.
    ref = (ref or '').strip() or kind.name
    said = kind.headings().get('updated' if editing else 'created')
    if said and holds_token(said):
        filled = fill(env, said, record=record)
        if holds_token(filled):
            # The named column is empty or gone. The guessed name is the
            # subject of the lead, not the sequence: leave it out.
            filled = _BRACED.sub('', filled)
        return ' '.join(filled.split())
    if said:
        return ' '.join((said % ref if '%s' in said else said).split())
    lang = pwa_lang(env, httprequest, user=user)
    ctx_env = env(context=dict(env.context, lang=lang))
    source = 'Updated: %s %s' if editing else 'Created: %s %s'
    return ' '.join((_code(ctx_env, source) % (kind.name, ref)).split())
