- **Transform parameters no longer warn "Unknown argument", and an unknown transform is
  a one-line error.** `--transform heading-offset --heading-offset 2` worked but also
  printed `WARNING: Unknown argument: --heading-offset-offset`, and every transform
  parameter did the same. `--transform NoSuch` ended in a `KeyError` traceback; it now
  says `Unknown transform: NoSuch` and points to `all2md list-transforms` (exit 3).
- **HTML output keeps a heading's own id.** The HTML renderer made every heading id from
  its text, so `add-heading-ids --heading-id-prefix x-` changed nothing in HTML, and an
  AsciiDoc `[[setup]]` anchor became `id="getting-set-up"`, leaving `<<setup>>` links
  pointing nowhere. A heading that carries an id now keeps it, in the table of contents
  too; others are still named from their text.
