# Changelog

What changes for people who use this module, one section per published version, newest first. The heading is the git tag.

## owl1-1.0.809_owl2-1.0.809_owl3-1.0.809 (2026-12-26)

- Every Odoo version: the Tools button of the scripts list is drawn by pns_base, in the same place as in the other modules.
- Odoo 16 and later: the copy button of text fields uses pns_base's. Same words as before.

## owl1-1.0.807_owl2-1.0.807_owl3-1.0.807 (2026-12-14)

- Installing Secretary on a new database works again: the install stopped while setting up the scripts (every Odoo version).

## owl1-1.0.806_owl2-1.0.806_owl3-1.0.806 (2026-12-14)

- Odoo 15 installs the Odoo 14 version of the module with its own manifest (assets in the manifest), so its screens work there.

## owl1-1.0.805_owl2-1.0.805_owl3-1.0.805 (2026-12-14)

- Accept on the phone, and the Odoo button that hands a batch of photos over, now need the phone to be accredited, not an Odoo session. The first time the phone shows a padlock and a code; an AI administrator accredits it in AI Engine → Security → Approving devices. Each change records which phone accepted it.
- With only the API key the phone asks the AI, lists records, opens the calendar, takes notes and photos and prepares cards, like Cursor or Claude.
- A link with the temporary PIN (`/secretary/#pin=…`, in the Secretary column of AI Users) opens the walkie with the PIN already typed. On an iPhone, the install screen shows the PIN to paste.
- A Back button under the round button in the web app: it closes the menu, the share sheet or a half-filled card, like the phone's own back.

## owl1-1.0.790_owl2-1.0.790_owl3-1.0.790 (2026-12-11)

- Odoo 20 is supported (14.0 to 20.0).
- Security: Accept on the phone, for a change the AI proposes and for a card you dictated, now needs your Odoo session in that browser. The walkie key alone approves nothing. Without a session, the phone opens the Odoo sign-in; sign in, come back and tap Accept again.
- A change the AI proposes can also be opened and approved in Odoo from its card. Rejecting from the phone works as before.
- The tray refreshes when you come back to the app, so what you approved in Odoo leaves it.
- Unique keys of the walkie's own tables are kept on Odoo 19 and 20.

## owl1-1.0.787_owl2-1.0.787 (2026-12-11)

- Security: your conversations, dictated cards, photo batches and turns can only be read from Odoo; the walkie writes them, and only on your own rows. A saved conversation is cleaned again before the phone shows it.
- Security: a link in an answer can no longer break out of its address.
- Security: notifications are only sent to a public https push service, never inside your network, and without following redirects.
- Security: the walkie key is no longer accepted in the address of a request; the phone sends it in a header or the body, as it already did.

## owl1-1.0.786_owl2-1.0.786 (2026-12-11)

- First release. A voice walkie for Odoo on the phone: install it from the browser, hold to talk, and the AI answers out loud and on screen, with tables and links to the records.
- The AI works as you, with your rights. Any change it proposes waits until you confirm it on the phone, and then shows what was written.
- A round button creates or lists records by asking the fields one by one, and takes batches of photos to hand to another module (for example, supplier receipts).
- Conversations are kept per person, and a long answer arrives as a notification when it is ready.
