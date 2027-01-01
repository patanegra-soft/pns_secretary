# Changelog

What changes for people who use this module, one section per published version, newest first. The heading is the git tag.

## owl1-1.0.824_owl2-1.0.824_owl3-1.0.824 (2027-01-01)

- Importing scripts says what it leaves out: the fields of the file that are not known here, also in the translations, and the rows that cannot exist. The rest goes in, as before.

## owl1-1.0.823_owl2-1.0.823_owl3-1.0.823 (2027-01-01)

- Who made it: the years reach the current one, instead of stopping at 2026.

## owl1-1.0.822_owl2-1.0.822_owl3-1.0.822 (2026-12-30)

- Settings also shows the address to use the PWA in the browser without installing it, and how to write the one of any other Odoo.

## owl1-1.0.821_owl2-1.0.821_owl3-1.0.821 (2026-12-30)

- Settings puts the PWA first, as the way in for everyone, with the link to install it. The Android app comes after, for the phones IT sets up. The texts say which link goes to whom.
- The labels of the two links are translated into Spanish.

## owl1-1.0.820_owl2-1.0.820_owl3-1.0.820 (2026-12-30)

- The PWA version in the menu is the one of the open page. Before, an old page showed the version installed in Odoo.

## owl1-1.0.819_owl2-1.0.819_owl3-1.0.819 (2026-12-30)

- The reload button turns orange whenever the page left open is older than the one in Odoo. Before, the browser could renew its stored copy behind the open page and the button stayed off. Opening the app still brings the new version by itself.

## owl1-1.0.818_owl2-1.0.818_owl3-1.0.818 (2026-12-30)

- On Android, the phone app opened in the browser or installed from it asks «Camera» or «Gallery» when you add or retake a photo. Before, only the gallery came out. The camera takes one photo each time. The Android app (APK) does not change.

## owl1-1.0.817_owl2-1.0.817_owl3-1.0.817 (2026-12-29)

- A line is proposed when one value is at least twice as likely as any other for the Decision provider, instead of asking for its fixed minimum confidence, which is too much on a long list. The AI log shows the three likeliest. If the provider gives no odds, its minimum counts.

## owl1-1.0.815_owl2-1.0.815_owl3-1.0.815 (2026-12-29)

- A script line can name the AI context that says what goes in each of its values ("Explained by"). The AI reads those rules before proposing, and they weigh more than earlier records.
- More examples of each value are shown to the AI, and a repeated title counts once.

## owl1-1.0.814_owl2-1.0.814_owl3-1.0.814 (2026-12-29)

- A proposed line no longer waits for the customer: what the job is can be enough. Before, with several customers of that name, the list of that line came out too. Once the customer is picked, their history is weighed in.
- Each proposal is on the AI log (`field_proposal`), with what was answered and how sure it was.

## owl1-1.0.813_owl2-1.0.813_owl3-1.0.813 (2026-12-29)

- Odoo opens the database even when the new code is on disk and the module has not been updated yet. Before, it could refuse to start until the update.

## owl1-1.0.812_owl2-1.0.812_owl3-1.0.812 (2026-12-29)

- A script line can be proposed by the AI when nobody says it: "Propose from" names the line whose earlier records count, such as the customer. The AI weighs what was dictated and the last records of that customer. If it is sure, the line is filled in and marked "proposed"; if not, the list comes out with the likeliest first. It can always be changed, and a line you empty stays empty. Needs a provider with the Decision role; without one, the list comes out as before.

## owl1-1.0.811_owl2-1.0.811_owl3-1.0.811 (2026-12-29)

- With the AI on, «a notice for Acme, the hoist is stuck, for Thursday» opens the card already filled in. Before, the card opened and the sentence was lost.
- The phone app looks for a new version every time you come back to it, not only when it is loaded.

## owl1-1.0.810_owl2-1.0.810_owl3-1.0.810 (2026-12-29)

- Naming a customer by name and town, street or alias at once now finds it: «Acme, the one in Exampleton». Before, only the name counted and a town alone was thrown away. The towns and streets of the customer's own addresses count too.
- When several rows could be meant, the list shows the address of each one and how many records use it. What you use most comes first.
- A script line can list only what belongs to another line: `[('id', 'child_of', '{partner_id}')]` in "Which rows" offers the addresses of the customer on the card. If there is only one, it is filled in; if the customer changes, the old one goes.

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
