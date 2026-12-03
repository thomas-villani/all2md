- **A renderer's `local_files` and `network` flags now reach the renderer when the input
  is HTML or MHTML.** `--docx-renderer-local-files-allow-local-files`, the
  `--<format>-renderer-network-*` flags and their `[renderer_<format>.local_files]` and
  `[renderer_<format>.network]` config sections were passed on as bare option names, and
  the HTML parser, which has options of the same names, took them. The flag the 1.19
  advisory (GHSA-r22j-w6gv-233x) points to therefore never embedded an HTML page's
  images in a Word file, and instead let the HTML parser read local files or fetch remote
  ones, which you had not asked for. Options a renderer shares a name with the parser now
  go to the renderer only; Markdown input, whose parser has no such options, was not
  affected.
