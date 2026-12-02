- **An `.eml` reply chain is read from its HTML body when it has one**, so a signature or
  notice stays with the message it belongs to. The plain-text body loses the quote
  nesting, and everything after the innermost quote piled up under the oldest message.
  Messages read this way keep their formatting (bold, lists, links). An email with no
  quoted messages still uses its plain text, and so does a chain whose HTML shows fewer
  messages than its plain text; `--eml-no-include-html-parts` turns the HTML path off.
