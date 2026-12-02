- **`--eml-collapse-boilerplate` shows a long paragraph that repeats across messages only
  once**, such as the confidentiality notice a mail server appends to every reply. Off by
  default; only paragraphs of at least 120 characters (not counting spaces) with the same
  text are dropped, and the first copy stays. The mbox and Outlook parsers have it too
  (`--mbox-collapse-boilerplate`, `--outlook-collapse-boilerplate`).
