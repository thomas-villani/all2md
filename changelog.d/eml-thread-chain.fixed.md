- **An `.eml` reply chain reads as a thread: oldest message first, each under a heading
  naming its sender and date.** Messages were sorted by date, but most quoted messages
  had none (an `On <date>, <name> wrote:` line stayed in the body as text, and Gmail's Maps
  links inside an Outlook `Sent:` line hid the date), so they sorted to the top in
  reverse. Messages are now ordered by their place in the chain, which is right even
  without dates; `--eml-sort-order desc` puts the newest first and is no longer an
  advanced option. Each message gets an H2 such as `Dana Reyes — 11/30/26 16:50`, read
  from the quoted header block or the `wrote:` line, and the thread's subject is the H1
  once, without `RE:` (a message's own subject is shown only when it differs).
- **A 12-hour time in an email date keeps its PM.** `Sunday, November 29, 2026 1:00 PM`
  was read as 01:00, because Python's RFC 2822 parser ignores AM/PM. The `.eml`, mbox
  and Outlook parsers all read dates through the fixed helper.
- **A plain-text email body loses the links its mail client wrote out.** Outlook prints
  `a@b.com<mailto:a@b.com>` and `555-0100<tel:...>`, and Gmail links every word of a
  street address to Google Maps, which filled signatures with lines over 1,000
  characters long. These are removed, `google.com/url?q=` redirects are unwrapped, and
  a link with its own text (`notes<https://...>`) is kept.
- **Gmail's hidden preview line no longer appears as an extra message**, and the
  `-----Original Message-----` and underscore separator lines no longer end the
  previous message.
