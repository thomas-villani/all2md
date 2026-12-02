- **An HTML list placed directly inside another list is no longer dropped.** Word and
  Outlook write sub-bullets as `<ol><li>...</li><ul>...</ul></ol>`, with the inner list
  beside the items instead of in one. The parser read only the `<li>` children, so the
  sub-bullets vanished without a warning; they now belong to the item before them, as
  browsers show them.
