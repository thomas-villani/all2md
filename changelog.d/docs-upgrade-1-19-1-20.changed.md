- **The docs now explain what changed in 1.19 and 1.20.** Troubleshooting has an "Upgrading
  to 1.19 and 1.20" section: local images skipped when rendering, a Word template's text
  left out, RST includes refused, `serve` removed, the "N images were dropped" notice, PDF
  running headers moved out of the text, and the new email thread layout. The Markdown to
  Word guide, the quick start, the Python API limitations and the CLI reference show how to
  embed local images (`--docx-renderer-local-files-allow-local-files`), and the CLI
  reference gains Word output, `--rst-parse-includes`, `--eml-sort-order` and
  `--eml-collapse-boilerplate` entries. SECURITY.md lists both 1.19 advisories and says
  only the latest release gets fixes.
- **The bundled agent skill's Word example imports from the right module.** Its
  `generate` reference imported `DocxRendererOptions` from `all2md.options.docx_render`,
  which does not exist; it now uses `all2md.options`, and covers templates and local images.
