# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [1.21.0] - 2026-12-04

### Changed

- **Chunking strategies `semantic`, `token`, and `char` now work without `tiktoken`.**
  `WhitespaceCounter` now exposes word-boundary `token_spans()`, allowing `TokenChunker`,
  `CharChunker`, and `chunk_ast` to run with `--token-counter whitespace` or fall back
  automatically under `--token-counter auto` when `tiktoken` is not installed. `tiktoken`
  remains the default whenever installed ([#687](https://github.com/thomas-villani/all2md/issues/687)).
- **The cheatsheet's commands run as written** (`all2md help cheatsheet` and the docs page).
  The batch lines used `-o`, which names one output file, so they printed everything to
  the screen; they now use `--output-dir`, as does `--split-by`. `search --semantic` is
  `--vector`, and `generate-site` and `arxiv` have their required `--output-dir` and
  `-o`. New lines cover `--template-docx`, embedding local images in Word output, PDF to
  Word, grep's `-l`/`-q` and exit codes, `--math unicode`, `--clickable-links`,
  `--attachment-mode base64` and `all2md mcp`.
- **Installation guide corrected.**
  - The uv recipes now install `"all2md[all]"`; a bare `uvx all2md document.pdf` has no
    PDF support.
  - Every extra is quoted, so the commands work in zsh.
  - It lists the extras that `[all]` leaves out, what the base install reads, and the
    real missing-package error.
  - The development setup is now `uv sync --extra all --extra dev`.
  - It describes the MCP server's `Dockerfile`.
- **SECURITY.md and the troubleshooting guide corrected.**
  - SECURITY.md:
    - Vulnerabilities are reported privately through GitHub's "Report a vulnerability", with
      email as the fallback.
    - The allowlist example now uses `validate_local_path` with `allow_cwd_files=False`. The
      old example used `validate_local_file_access`, which passes any path that isn't a
      `file://` URL.
    - The archive example uses `ZipOptions`.
    - The claim about checking permissions and symlinks is replaced by what all2md does:
      it resolves paths before checking an allowlist.
  - Troubleshooting:
    - `--safe-mode` is no longer listed as a preset for untrusted HTML, because it turns
      on remote fetching.
    - The page-chunking loop counts pages from 1.
    - The format name is `plaintext`, not `txt`, and the repository URL is fixed.
    - Scanned PDFs point to OCR and `all2md report`, and the image section explains the
      images-dropped notice.
    - The email section describes the 1.20 thread model.
- GitHub Discussions links, which went nowhere, now point to Issues or the troubleshooting
  guide.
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
- **README corrected and brought up to 1.20.**
  - The core has four small dependencies, not none.
  - The source-code count reads 110+, not "nearly 200".
  - Textile and 7Z/RAR need their extras, and the Jinja extra is `templates`.
  - `[all]` covers nearly everything, not everything.
  - The MCP tool list has `list_workspace_files`, marks the two write tools as opt-in,
    and the example config reads your documents folder instead of a temp folder.
  - It now shows `--template-docx`, PDF to Word and its footnote measurement, and how to
    allow local images in Word output.

### Fixed

- **A file named on the command line is converted whatever its extension.**
  `all2md data.csv.gz`, `rcat notes.md.xz` and `all2md notes --format markdown` said "No
  valid input files found", because a named file had to carry one of the registered
  extensions, the same filter that picks files out of a folder. `.gz`, `.bz2` and `.xz`
  files, and files with no extension, already converted through the Python API and
  stdin. The filter now applies only to what a folder or a glob expands to.
- **A flag you type now overrides a security preset, as the CLI said it would.**
  `--safe-mode`, `--paranoid-mode` and `--strict-html-sanitize` were applied after every
  flag, so `--paranoid-mode --html-max-asset-size-bytes 10485760` still capped assets at
  5 MB, and `--html-network-allow-remote-fetch` could not relax one setting, in whichever
  order they were given, while the CLI printed that explicit flags win. A preset now
  sits above environment variables and the config file and below the command line's own
  flags; the rest of the preset still applies.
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
- **A one-line Markdown heading is read as Markdown.** `echo "# Notes" | all2md -` and
  `to_markdown("# Hello World")` gave `\# Notes`, because content-based detection asked
  for two kinds of Markdown mark. Text that is a single heading line and nothing else is
  now Markdown; shebangs, `#include`, hashtags and comment lines followed by code are
  still plain text.

### Security

- **The lockfile moves to lxml-html-clean 0.4.7.** lxml-html-clean 0.4.6 and older can
  let script through its cleaner in two ways: a comment that closes `<noscript>` in the
  browser (CVE-2026-141555, GHSA-vfhw-gfwp-vxfj), and `javascript:` in an iframe's
  `srcdoc` or an SVG animation's values when attributes are not restricted to the safe
  list (CVE-2026-141556, GHSA-5gvf-7wqf-r4cv). It arrives only through readability-lxml,
  in the `html_readability` and `all` extras, and all2md runs it only when readable-article
  extraction is turned on for HTML input. `uv.lock` pins only development and CI; an
  install from PyPI resolves its own versions, so upgrade it in your environment if it
  is older.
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

## [1.20.0] - 2026-12-02

### Added

- **The CLI says when it leaves images out.** Images stay off by default (secure by default), so a
  document's pictures used to vanish without a word. A conversion that drops any now prints
  "N images were dropped, use `--attachment-mode base64` to include." on stderr. Typing any
  `--attachment-mode` (or a format's own) is a choice and silences it.
- **`--eml-collapse-boilerplate` shows a long paragraph that repeats across messages only
  once**, such as the confidentiality notice a mail server appends to every reply. Off by
  default; only paragraphs of at least 120 characters (not counting spaces) with the same
  text are dropped, and the first copy stays. The mbox and Outlook parsers have it too
  (`--mbox-collapse-boilerplate`, `--outlook-collapse-boilerplate`).
- **A `Dockerfile` for the MCP server, and a `glama.json` claiming the Glama listing.**
  The image builds `all2md-mcp` from the checkout with `uv sync --frozen --extra mcp`,
  runs as a non-root user, and serves stdio from `/workspace`, which is the default
  read/write allowlist; mount the folder the server should see there. `glama.json`
  names the maintainer so the [Glama](https://glama.ai/mcp/servers) listing can be
  claimed and run from the image. The image is not published to a registry.
- **PDF footnotes become real footnotes.** A page's notes below Word's short separator rule
  (at the left margin, low on the page, set smaller than the body, each opened by a small or
  raised label) now become footnote definitions, and the raised numbers in the text that
  match them become footnote references, so Markdown gets `[^1]` and Word gets real
  footnotes. Before, the note text stayed at the foot of each page in the body, and each
  reference number was glued to the word before it ("Rules1"). A note continued onto the
  next page is joined to its start. Text under a short rule that carries no labels (a
  signature line) is left alone. On 755 Word documents made into PDFs by Word, 86% of the
  footnotes come through, against 61% for Word's own PDF import. Turn it off with
  `--pdf-no-detect-footnotes` (`PdfOptions.detect_footnotes`). *Corrigendum (2026-12-02):
  as released, this entry named the flag `--no-detect-footnotes`, which does not exist.*

### Changed

- PDF → Word: a bold run-in title (`**5. Indemnification.** The Company shall ...`) now runs on into its text on the same line, as the PDF set it, instead of standing on a line of its own. The title stays a heading in Word's navigation pane and table of contents: the DOCX renderer writes it with Word's style separator (a hidden paragraph mark) and gives back the stop the PDF parser cut from the title. Markdown output is unchanged.
- **An `.eml` reply chain is read from its HTML body when it has one**, so a signature or
  notice stays with the message it belongs to. The plain-text body loses the quote
  nesting, and everything after the innermost quote piled up under the oldest message.
  Messages read this way keep their formatting (bold, lists, links). An email with no
  quoted messages still uses its plain text, and so does a chain whose HTML shows fewer
  messages than its plain text; `--eml-no-include-html-parts` turns the HTML path off.
- PDF: a bold title run into its paragraph's text becomes a heading only when it numbers a section ("Section 5.", "Article III", "8.1 Term."); a bold lead-in with no number, or with a list's "1." or "(b)", stays in bold at the head of its paragraph, as Word sets a body paragraph or a numbered list item.
- **A PDF's running header and footer leave the body.** Word prints a document's header
  and footer on every page, and the converter read them as body paragraphs: the header
  above page 1's title, a footer and the next header between every two pages of text.
  A line repeated at the same place in the outer tenth of the page on two or more pages,
  clear of where the body starts, with nothing between it and the page edge and outside
  any table, is now taken out of the body and kept in the document metadata as
  `page_header` / `page_footer`. Other distinct running lines (an even page's running
  head beside an odd page's) are kept in `page_header_alternates` /
  `page_footer_alternates`. A page number that steps with the page becomes `{page}` and
  the page count `{pages}`, so `Lease, page 3` is kept as `Lease, page {page}`; when
  the numbering starts somewhere other than 1, `page_number_start` records where. A
  single-page PDF is never searched. `extract_running_headers_footers=False`
  (`--pdf-no-extract-running-headers-footers`) restores the old output;
  `trim_headers_footers` and `auto_trim_headers_footers` still delete margin text instead.
- **PDF → Word writes a real header and footer.** The DOCX renderer turns `page_header`
  and `page_footer` metadata into the document's Word header and footer, `{page}` and
  `{pages}` as live `PAGE` and `NUMPAGES` fields, and starts the page numbering at
  `page_number_start`.
- all2md now requires Python 3.11.5 or later (was 3.11). Every Soup Sieve release that fixes its four 2026 denial-of-service advisories (GHSA-4j63-6c4x-wfg4, GHSA-mmhr-3c5m-f64f, GHSA-7g44-g9rc-x53w, GHSA-6655-6qjp-jx7x) needs 3.11.5, and the locked development environment moves to Soup Sieve 4.1.1. all2md uses CSS selectors only for the HTML renderer's `template_selector` and `toc_selector`, applied to the caller's own template, so converting an untrusted document never reached the affected code.

### Fixed

- **HTML `http:` links are kept.** With the default `require_https=True`, the HTML parser
  emptied the target of every `http:` and `ftp:` link it wrote to the output
  (`[old link]()`) and logged a warning for each one. `require_https` governs what the
  converter *fetches*, and a link in the output fetches nothing, so it no longer applies
  to links. Dangerous schemes such as `javascript:`, `data:` and `vbscript:` are still
  removed (#685).
- **Chunks packed to `max_tokens` no longer overshoot it.** With tiktoken, the `semantic`
  (token) and `sentence` strategies could emit a chunk one token over the limit ("Chunk 62
  exceeds max_tokens (257 > 256)"), which was then re-split by character, cutting a word
  and leaving a fragment chunk behind. The sentence, paragraph, line and section chunkers
  now check the real count of each candidate span (separators included) rather than a sum
  of each unit's own count, and the token chunker shrinks a window whose re-sliced text
  counts over the limit (#686).
- **PDF section headings set in bold at the body size are now headings.** Contracts, and
  EDGAR filings in particular, set their section headings in bold at the size of the text
  (`ARTICLE 5 INDEMNIFICATION`, `9.1 Notices`), so the font-size rules could not admit
  them: 120 contracts from CUAD produced 11 headings between them, and a bold title often
  ran into the paragraph below it. A paragraph is now cut where the weight changes, and
  a short paragraph set all in bold (at most two lines and twelve words) becomes a
  heading ranked under any heading admitted by size. It does not when it reads as prose,
  or when it is a caption or figure label (`Table 1`, `E E E E`), a contents-page entry
  or column (`Page`, a dot leader), a running head with its page number, or a bullet; with
  layout analysis on, lines the model places in a figure, list, table, caption or page
  header are left alone. `header_use_font_weight=False` turns it off. Run-in headings
  (`**5. Indemnification.** The Company shall ...`) are not split yet.
- On the PMC born-digital dev corpus with layout analysis off, section-heading recall rises
  from 23.4% to 38.4% and precision from 51.9% to 54.7%, with no heading lost; block
  structure rises 0.0162 with layout analysis off and moves -0.0005 with it on, and text,
  reading order and tables do not move.
- **PDF run-in section titles are split from their text.** Contracts often set a clause's
  title in bold at the head of its first line and run the text on after it
  (`**5. Indemnification.** The Company shall ...`, `8.1 **Term**. This Agreement ...`),
  so no line was all bold and the clause stayed one paragraph with a bold opening. The
  title now becomes a heading, ranked with the bold titles set on their own line, and the
  text after it a paragraph. A title must end in `.` or `:` (or carry its own number,
  `**9.6 Expiration** Upon ...`), be followed by a sentence, and pass the bold-title
  checks; defined terms (`**"Affiliate"** means`), notes (`**Note:**`), attestations
  (`**IN WITNESS WHEREOF,**`), an article's front-matter fields (`**Received:**`,
  `**Citation:**`, contributor roles), caption labels, a reference entry's bold author,
  bold sentences and drop caps are left alone. A line that
  opens in bold after a sentence ends now starts a new paragraph, so one clause no longer
  runs into the next. Bold titles also lose a closing `.` or `:` (`3. COMPENSATION.`
  becomes `3. COMPENSATION`), and a blank line set in the regular weight above a bold
  title no longer keeps it from being one. `header_use_font_weight=False` turns this off.
- On 120 CUAD contracts the run-in rule adds 285 clause headings across 21 contracts; a
  hand sample of 50 found all 50 real. On the PMC born-digital dev corpus with layout
  analysis off, section-heading recall rises from 38.4% to 41.5% with no heading lost
  (precision 54.7% to 54.2%); block structure rises 0.0025 with layout analysis off and
  0.0027 with it on, and text, reading order and tables do not move.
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
- **The space between two inline HTML elements is kept.** `<b>a</b> <i>b</i>` became
  `**a**_b_`: text that was only whitespace was dropped wherever it stood, so words in
  neighboring `<span>`, `<b>`, `<i>` or `<a>` elements ran together. Whitespace beside a
  block, a line break or the edge of its parent is still dropped.
- **An HTML list placed directly inside another list is no longer dropped.** Word and
  Outlook write sub-bullets as `<ol><li>...</li><ul>...</ul></ol>`, with the inner list
  beside the items instead of in one. The parser read only the `<li>` children, so the
  sub-bullets vanished without a warning; they now belong to the item before them, as
  browsers show them.
- **`--math unicode` names `\gcd`, `\lcm`, `\deg`, `\det`, `\ker` and the other named
  functions, and writes `\bmod`, `\mod` and `\pod`.** pylatexenc, which supplies the
  symbols, knows only some of LaTeX's named functions, so `\gcd(a,b)` reached the terminal
  as written; `\arg`, `\dim`, `\hom`, `\ker`, `\lg`, `\Pr`, `\cot`, `\sec` and `\csc` did
  too. The terminal renderer now names all of them itself, with the table the DOCX
  equation writer already used, which gains `lcm` (not LaTeX's, but defined so often that
  a formula using it means the function). `a \bmod n` is `a mod n`, `\mod{n}` is `mod n`
  and `\pod{n}` is `(n)`, beside the `(mod n)` that `\pmod` already gave; the DOCX writer
  makes the same three upright `mod` runs instead of writing the macro as text.
- **A subscript containing words keeps its `_`.** The space inside `\text{ prime}` was
  squeezed out with the math spaces, so `\prod_{p \text{ prime}}` read as `∏ₚₚᵣᵢₘₑ`; it is
  now `∏_(p prime)`, as `\sum_{i \in S}` is `∑_(i ∈ S)`. A single word still drops to
  subscript letters (`x_{\text{max}}` is `xₘₐₓ`).
- **`--math unicode` no longer drops or misplaces parts of a formula.**
  `\displaystyle` took the next symbol as its argument and deleted it, so
  `\displaystyle \sum_k a_k` lost its `∑`. A script inside a script that Unicode cannot
  raise went bare, so `2^{2^n}` read as `(2²)ⁿ`; it is now `2^(2ⁿ)`, and two symbols
  (`e^{i\pi}`) take parentheses too. `\overbrace{a+b}^{n}` put the label on `b` alone and
  is now `(a+b ⏞ n)`; `\boxed{x = 2}` is `⟦x = 2⟧`, no longer the Iverson bracket
  `[x = 2]`; `\operatorname*` no longer leaks its star, and `\not\equiv b` keeps its
  space.
- **Macros `--math unicode` left as LaTeX are now written out.** The logic symbols
  (`\implies`, `\iff`, `\land`, `\lor`, `\neg`, `\bot`, `\models`), `\|`, `\ne`, `\Re`,
  `\Im`, `\qed` and some forty more that pylatexenc does not name; the DOCX equation
  writer takes the same table, so Word no longer gets them as text either.
  `\stackrel`, `\overset` and `\underset` become a script (`=ᵈᵉᶠ`, `arg maxₓ`), as do the
  labels of `\xrightarrow` and its kin; `\substack` rows share one script
  (`∑_(p ≤ x; p ≡ 1 mod 4)`); `{a \over b}` and `{n \choose k}` are a fraction and a
  binomial. `\color`, `\colorbox`, `\phantom`, `\hspace`, `\hline` and the struts are
  shown as what they leave behind, and `\cancel` strikes its argument through.
- **`--math unicode` reads closer to typeset math.** `\mathbf`, `\boldsymbol` and `\bm`
  use Unicode's mathematical bold letters (`𝐯`, `𝜶`) and `\mathbb{1}` is `𝟙`, as
  `\mathbb{R}` already was `ℝ`. A differential or a factorial is one term in a fraction
  (`∂²f/∂x∂y`, `d²y/dx²`, `xⁿ/n!`, not `(∂ x ∂ y)` or `(n!)`). `45^\circ` is `45°`,
  `A^\top` is `Aᵀ` and `x^\prime` is `x′`. No space is left inside `⟨x, y⟩`, `⌊x⌋`,
  `\left\| x \right\|` or `\lvert y \rvert`, and the space `\text{ if }` keeps replaces
  the math space beside it instead of doubling it (`if x`, not `if  x`), so a `\quad`
  is two spaces.
- **PDF paragraphs no longer run into their neighbors when a document sets no space between
  them.** Many Word documents mark a paragraph's end only with an empty line, a bullet, or a
  line that stops short, and the text on either side used to run together into a single
  paragraph. An empty line (or a bullet whose glyph extracts as a space) now ends the paragraph.
  So does a line that stopped early enough for the next line's first word to have fitted after
  it, since Word only wraps when the next word does not fit. On 755 Word documents from
  elsewhere, made into PDFs by Word, the share of paragraphs kept whole rose from 26% to 57%.
  A line ended with a manual line break now becomes its own paragraph, which looks the same.
- **PDF → Word keeps the body text's font, size and spacing.** A converted PDF came out
  in Calibri 11 with 1.15 lines and 10pt between paragraphs whatever it was set in, so
  a 10pt Arial report ran a page longer in Word than in the PDF and a 12pt Calibri one a
  page shorter. The PDF parser now records a `body_style` metadata entry: the commonest
  font (named as Word names it, from the embedded font where it can) and size of the
  body text, its line spacing as the multiple Word would set, and the space between
  paragraphs, read only from text kept as body (not table cells, running headers and
  footers, tables of contents or OCR pages). The DOCX renderer applies them to the
  Normal style and the document's paragraph defaults; a font or size passed in
  `default_font` / `default_font_size` wins, and a reference template keeps its own.
- **PDF → Word keeps the space around headings.** Converted headings kept Word's own
  spacing (24pt above Heading 1, 15pt under the Title, with a rule beneath it) whatever
  the PDF used. Each `heading_styles` level now also records `space_before` and
  `space_after`, read from the body lines just above and below its headings the way
  Word lays lines out: a font's Windows ascent above the baseline, its descent below,
  and the larger of two paragraphs' facing spaces between them. The DOCX renderer sets
  them on the heading styles, set single-spaced, and drops the Title's rule. On the
  Word-made test documents every heading now lands within a fifth of a point of where
  the PDF printed it.
- **PDF → Word keeps how the headings looked.** Converted headings came out in Word's
  built-in 14pt and 13pt styles whatever the PDF used, so a lease headed in 20pt
  Calibri Light ran a page short in Word. The PDF parser now records a
  `heading_styles` metadata entry: for each heading level, the size, font, weight and
  color most of its headings were printed in (a bold title set at the body size takes
  the body's size and font). The DOCX renderer applies them to the Heading styles, and
  to Title when a leading heading is promoted to it; sizes passed in
  `heading_font_sizes` win, and a reference template keeps its own.
- PDF: a heading printed over two or more lines is one heading when each line is its own text block, as Word writes a centered title, instead of one heading per line.
- PDF: a form laid out as a grid of short labels and their answers stays a table when one answer is a long paragraph. The check that turns a fenced passage of prose back into a paragraph read the long answer as the whole grid; five or more rows that open on a short label now mark the grid as a form.
- PDF: a bordered table whose rows are cut at different column widths, or that has merged cells, is no longer thrown away as "mostly empty". PyMuPDF's table finder leaves a gap wherever a row has no cell of its own, and the empty-cell guard counted those gaps as empty cells, so registers, schedules and forms from Word lost their tables and came out as run-together text. A grid with text in most of its rows is now judged on its real cells only; charts and frames around a page's running head are still rejected.
- **A PDF typed in a monospaced font is now prose, not one big code block.** Letters and
  memos set entirely in Courier came out as a single code block (or every span as inline
  code), because monospace was read as a sign of code even when it was the body font. When
  at least 60% of a document's text is monospaced, monospace no longer marks code.
- **PDF → Word keeps the page breaks the author put in.** A section the PDF started on a
  new page ran on below the previous one in Word, so the document came out shorter and
  every later page broke somewhere else. A page counts as ended on purpose when it
  stopped with room to spare for what opens the next page (its first three lines of
  text, as Word keeps a heading with the two lines after it, or a figure or table that
  opens it, whole), or when the next page is a different size. The block that opens the
  new page gets `page_break_before` in its metadata, and the DOCX renderer sets Word's
  "Page break before" on it. Markdown output is unchanged.
  `keep_page_breaks=False` (`--pdf-no-keep-page-breaks`) turns it off.
- **PDF → Word keeps the paper size, orientation and margins.** A converted document
  came out on portrait US Letter with one-inch margins whatever it was printed on, so an
  A4 lease and a landscape financial summary changed shape. The PDF parser now records a
  `page_setup` metadata entry: the commonest page size (and `orientation: landscape`),
  and, on documents of two or more pages, the margins and the header and footer
  distances, read from where the body text starts and stops and snapped to the values
  documents are set with (eighth-inch steps, whole and half centimetres). The bottom and
  right margins mirror the top and left unless the text demonstrably runs further: a
  page's text stops short of them for many reasons, so a shorter page proves nothing.
  The DOCX renderer applies it to every section; a reference template keeps its own
  page setup.
- **PDF paragraphs and numbered clauses keep their boundaries.** A paragraph no longer
  breaks after an ordinary line because the leading below it happened to be 5.1pt rather
  than 4.9pt: the gap between two lines is now the white space between them, not the
  distance between their bottoms. Numbered clauses set on a hanging indent, such as Word's
  `1.1`, `1.2` and `(a)` with the number at the margin and the text at a tab stop, now come
  out one per paragraph instead of running together. A long figure caption is no longer
  cut short with its remainder left in the body: the paragraph that holds the whole
  caption completes it, and a soft hyphen no longer stops a caption's body copy being
  recognized. On the PDF to Word lane, paragraphs left whole go from 109 to 128 of 128 and
  list items in their own paragraph from 32 to 47 of 47. On the PMC born-digital dev
  corpus, block structure rises 0.0013 with layout analysis on and off, and text content
  0.0029 with it off.
- PDF: a bold label that opens paragraph after paragraph (a script's speaker, a form's "Rationale:", "Question # 3:") stays in bold at the head of its paragraph instead of becoming a heading each time, and a bold reference entry ending in its year ("Graner, A., and E. Bauer. 1993.") is no longer read as a run-in heading.
- **Shaded PDF table cells no longer add empty columns.** Word shades a cell twice, once
  over the whole cell and once inset by its padding, and table detection took the edges
  of both as column boundaries: a vendor form's 4x4 grid of shaded labels arrived as 4x8
  and was then rejected as mostly empty, and an annual report's 6x4 table with a shaded
  header and banded rows came out 6x12. The padding strips (empty columns of one shared
  width, at most 10pt) are now folded back into the columns they belong to, and the text
  of an unshaded row, drawn as one cell across the strips, lands in its own column. A
  grid is left as it was when its strips differ in width (a page laid out in boxes),
  when a row's cells overlap, or when the page has words inside the table that no cell
  holds.
- On the PDF-to-Word lane, table cells in the right place rise from 99 to 151 of 451;
  both shaded tables now match exactly. On the PMC born-digital dev corpus, text, reading
  order, block structure and table content do not move in either layout mode. Across a
  990-PDF fuzz pool, 42 documents change: columns that held nothing are dropped and
  tables the empty-cell guard had flattened into one line of text come back as grids,
  with no word lost beyond hyphenated words rejoined.
- **A short PDF paragraph in a block of its own no longer runs into the next one.** PyMuPDF
  often gives each short paragraph (an agenda item, a clause) a block of its own, where the
  short-line test could not see it, and the merge joined them. The merge now asks the same
  test across the block boundary, against the width of the paragraph's column on the page.
- **A PDF table split by a page break is one table again.** Word carries a long table
  over to the next page at the same x positions, often repeating its header row there,
  and the converter read it as two tables with the page's footer and the next page's
  running header between them. When one page ends in a table and the next begins with
  one that has the same columns at the same left and right edges, with only margin text
  between them, the second table's rows now join the first; a repeated header row is
  dropped, and the footer and header text move after the joined table. Across 990
  public PDFs (GovDocs1, Common Crawl, EDGAR contracts) 129 continuations join, in 30
  documents; no word leaves any document, and the only words dropped are repeated
  header rows. `join_split_tables=False` (`--pdf-no-join-split-tables`) turns this off.
- A table's last row is no longer printed a second time after the table when Word's
  empty paragraph below the table falls in the same text block. Such a block now
  belongs to the table when its printed lines lie inside it, as well as when most of
  its area does; the first test applies only to blank lines just below the text, so
  text crossing a table's edge (a rotated heading beside a landscape table) stays put.
  It removes a doubled total or last row in 8 of the 990 documents.
- PDF: a shaded table from Word keeps its shape. Word paints a shaded cell once over the whole cell and again behind each paragraph, a little way in, in the same color; table detection took the edges of those inner fills for cell boundaries, which nobody can see, and cut every shaded cell into slivers and one row per paragraph, so a 9×7 table came out 43×21. Fills nested inside one of their own color are now set aside before tables are detected.
- **PDF section headings are no longer dropped from documents with few font sizes.** The
  percentile filter ranked a document's *distinct* font sizes and, with fewer than eight
  of them, kept only the largest. A Word export, with three to five sizes, came out with
  its title as the only heading. It is now off by default (`header_percentile_threshold`
  0; set 75 to restore it), and a size needs 3 lines rather than 5 to be a heading size
  (`header_min_occurrences`). On the PDF to Word lane, 38 of 52 headings are found, up
  from 12; the 12 still scored as misses are numbered titles ("Article 1 Basic Terms")
  whose number the source document keeps in list numbering.
- **A misread body size no longer turns prose into headings.** When two sizes set
  near-equal amounts of text, body detection can pick the wrong one, and the real body
  size then clears every test above "body". A size that sets more than a quarter of the
  text now counts as a heading size only for its bold lines.
- **Headings that read as prose or a bare number become paragraphs.** A finished heading
  with no letter (page numbers, table figures), ending in a comma, semicolon or hyphen,
  opening with a lowercase word (labels such as `a.` and `iv.` excepted), or ending in a
  full stop after eight or more words is emitted as a paragraph.
- On the PMC born-digital dev corpus with layout analysis off, section-heading recall rises
  from 15.7% to 23.4% and precision from 41.2% to 51.9%; block structure rises 0.0111
  with layout analysis off and 0.0022 with it on, and text, reading order and tables do
  not move.
- **A re-run fidelity lane now clears a stale failure before release.** The release job
  read only the latest *scheduled* run of the corpus, DOCX ledger, OmniDocBench and PMC
  lanes, so a monthly lane that failed on the 1st blocked every tag until the next month,
  even after the fix was merged and a manual run on `main` passed. It now reads the
  newest finished run on `main`, scheduled or dispatched, and prints its commit.
  Runs on other branches, cancelled runs and dispatches that do not gate (baseline
  recordings, PMC subsets or other layout modes, now titled `[not a gate]`) are not
  counted.
- `uv.lock` stays in step with `pyproject.toml`. Dependabot now watches the `uv`
  ecosystem, which updates both files in one PR, where the `pip` ecosystem changed only
  `pyproject.toml` and left the lock behind (ruff 0.17.3 in the lock, 0.17.4 pinned).
  CI runs `uv lock --check`, so a pin changed without re-locking fails on its own PR.

### Security

- **The lockfile moves to dnspython 2.9.2 and opentelemetry-api 1.45.2.** dnspython 2.9.1
  and older can be driven to excessive memory and CPU use (GHSA-vvf4-9x63-8xvv), and
  opentelemetry-api 1.45.1 and older parse a crafted `traceparent` header in quadratic
  time (GHSA-mf5v-w3w3-f6cg). Both arrive only through fastmcp, in the `mcp` and `all`
  extras. `uv.lock` pins only development and CI; an install from PyPI resolves its own
  versions, so upgrade them in your environment if they are older. `all2md mcp` serves
  over stdio and reads no `traceparent` header from the network.
- **all2md now requires mistune 3.3.4.** Older releases take quadratic time on crafted
  links (CVE-2026-97698, GHSA-phmp-hrw4-r36r) and crafted inline images (CVE-2026-97699,
  GHSA-ww7q-mxrj-5ffg). mistune is a core dependency that parses Markdown input, and the
  old floor, 3.3.2, let an environment keep an affected release; an upgrade of all2md now
  pulls it forward.

## [1.19.0] - 2026-11-06

### Added

- A new benchmark lane, `benchmarks/pdfword`, measures PDF to Word conversion on scripted contracts, reports
  and forms. Word builds each document and exports it to PDF, so the source document is the truth, and Word's
  own PDF import is scored beside ours.
- `--template-docx` now warns on stderr when the output isn't Word, for example with no `--out` or with
  `--out answer.pdf`, instead of silently ignoring the template. The conversion still runs. A template set
  in a config file doesn't trigger the warning.

### Changed

- **The documentation now opens on what you want to do.** The landing page leads with six everyday
  tasks, each with a working command and a link to where it is explained, instead of a feature list
  and more than 350 links. The sidebar is grouped into Get started, Guides, Formats, Reference,
  Explanation, Extending all2md and Engineering notes. No page has moved, so existing links keep
  working.
- **Breaking: a DOCX template now gives you its styles, not its text.** With `--template-docx`, the new
  short name for `--docx-renderer-template-path` (`template_path`), the output uses the template's styles,
  page setup, headers and footers, and leaves out its body text: `clear_template_body` now defaults to
  `True`. If your template's text belongs in every document, such as a letterhead or a cover page, add the
  new `--docx-renderer-no-clear-template-body` (`clear_template_body=False`), or that text will silently
  disappear from your output. `--docx-renderer-clear-template-body` still works but is no longer needed.

### Removed

- **`all2md serve` is gone, as announced in 1.18.** `all2md view` on a folder or a glob
  does what it did, so the command, its flags and its `[serve]` config section are
  removed, along with the server's single-document mode, which only `serve` could reach.
  Running `all2md serve` now prints an error pointing to `view`, rather than treating
  `serve` as a file name and converting the folder to stdout; a real file named `serve`
  still converts. A leftover `[serve]` section is ignored, and a Windows folder entry
  installed before 1.18 needs `all2md context-menu install` again.

### Fixed

- **ODP templates load successfully and retain their existing slides.**
  Use odfpy's document loader and style namespace when loading a template and
  selecting its first master page. Existing slides, masters, layouts and styles
  are retained, and new slides are appended as before. Template-content policy
  for PPTX, ODT and ODP remains undecided.
  ([#671](https://github.com/thomas-villani/all2md/issues/671))
- **CSV exports keep values in their columns after a merged cell spans rows.**
  Header and body rowspans now use the shared table layout, including effective
  spans when merges collide. The existing `repeat`, `blank` and `placeholder`
  modes apply to every covered position. Ordinary ragged rows and colspan-only
  output keep their existing lengths and values.
- Tables in a Word file made with a DOCX template no longer lose their borders when the template defines no
  table style. Word only saves a table style once a document uses it, so templates made in Word usually have
  none; the output now gets `Table Grid` instead. `table_style=None` still gives a plain table.
- **The OmniDocBench gate is green again, and a locked dependency bump can no longer
  turn it red unannounced.** Pillow 13 (#634) changed the baseline's recorded runtime, so
  the 2026-11-01 run reported identity drift with every score unchanged to the last digit.
  The baseline now records that run, and a per-PR test compares its PyMuPDF,
  pymupdf-layout, pytesseract and Pillow versions with `uv.lock`, so a bump fails on its
  own pull request rather than at the next monthly run. Tesseract and its language data
  come from the runner image, so only the gate itself can see them move.
- `all2md view DIR` shows an edited document on the next refresh. A page stayed as it was first converted
  until the server was restarted, and a deleted document kept being served until the next folder scan; it now
  gives a 404 straight away.

### Security

- **Breaking: a document can no longer copy files from your machine into its output
  (GHSA-r22j-w6gv-233x).** Rendering to DOCX, PPTX, PDF, ODT, ODP, EPUB or an arXiv
  bundle used to read any local path an image pointed at, from any input format and
  even under `--safe-mode`. ODT, ODP, EPUB and arXiv took any file, not only images,
  so a Markdown or HTML file you did not write could embed your secrets in a document
  you then shared. Local images now follow the same `local_files` policy as HTML
  input: off by default, with a warning naming the flag when one is left out. To embed
  the images of a document you trust, add `--<format>-renderer-local-files-allow-local-files`
  (`local_files=LocalFileAccessOptions(allow_local_files=True)`), optionally with an
  allowlist. Even then, the file must be an image under `max_asset_size_bytes`, and a
  relative path resolves against the source document's folder. Network paths such as
  `\\host\share` are now always refused, here and for HTML `file://` URLs, because
  opening one makes Windows connect to the host. `generate-site` copies images from
  each source file's own folder only. Thanks to santhreal for the report.
- **Breaking: an RST file can no longer read other files or fetch URLs into its output
  (GHSA-q9p2-g3hh-xx9c).** `.. include::`, and the `:file:` and `:url:` options of
  `raw` and `csv-table`, used to copy any local file (or a URL's response) into the
  Markdown, even under `--safe-mode`, so an RST file you did not write could leak your
  secrets or reach internal addresses. They are now refused by default, the rest of
  the document converts as before, and each skipped directive logs a warning. To
  convert a document you trust that relies on includes, add `--rst-parse-includes`
  (`RstParserOptions(parse_includes=True)`). Thanks to santhreal for the report.

## [1.18.1] - 2026-10-30

### Security

- **The `archive` and `all` extras now require brotli 1.2.1, and the `mcp` and `all`
  extras require fastmcp 3.4.10.** brotli 1.2.0 and older can write out of bounds while
  decoding (CVE-2026-111497, GHSA-9v8h-qqgm-4m35), and a 7z archive compressed with
  Brotli reaches that decoder through py7zr, which itself only requires brotli 1.2.0.
  brotli is now a direct requirement of the `archive` extra, or brotlicffi 1.2.1.0 on PyPy,
  so an upgrade pulls it forward. fastmcp 3.0 to 3.4.9 skip component authorization after
  transforms (GHSA-7xgj-8392-5q4r). The fastmcp floor rises from 2.11.3, so fastmcp 2.x
  is no longer supported.
- **The lockfile moves to authlib 1.9.1, dnspython 2.9.0, opentelemetry-api 1.45.1,
  filelock 4.2.4, virtualenv 21.14.13 and setuptools 84.1.0**, alongside the brotli and
  fastmcp versions above. authlib fixes JWS/JWT signature forgery and validation bugs,
  which all2md's stdio MCP server does not reach because it configures no
  authentication; dnspython fixes excessive CPU use parsing DNS names; filelock,
  virtualenv and setuptools are development tooling only. `uv.lock` pins only
  development and CI; an install from PyPI resolves its own versions, so upgrade these
  in your environment if they are older.

## [1.18.0] - 2026-10-25

### Added

- **Alerts and horizontal rules in DOCX output look the part.** A GitHub alert
  (`> [!NOTE]`) or an admonition from reST, MkDocs or AsciiDoc was written as a plain
  quote, its kind lost. It now opens with its label in bold ("Note", "Warning", or the
  admonition's own title) and has a bar down its left side, both in the GitHub color
  for its kind; other admonition kinds take the nearest one (`danger` is red like
  `caution`). The DOCX parser reads the five GitHub labels back, so an alert round
  trips. A thematic break (`---`) was a line of 75 gray box-drawing characters, which
  read back as text; it is now the bottom-bordered empty paragraph Word draws itself,
  and reads back as `---`.
- **Math in DOCX output is a Word equation.** The DOCX renderer wrote inline math as its
  LaTeX source between `$` signs and display math as a code block, so Markdown with math
  arrived in Word as source code. It now writes Office Math (OMML), which Word's equation
  tools edit: scripts, fractions and binomials, roots, accents, bars and braces, sums,
  products and integrals with their limits, named functions (`\sin`, `\lim_{x \to 0}`),
  `\left`/`\middle`/`\right` delimiters, matrices, `cases`, rows aligned at `&`, font
  styles (`\mathbf`, `\mathbb`, ...) and `\text`. A macro it does not know stays in the
  equation as written. The new `math_mode` option (`--docx-renderer-math-mode`) is
  `native` by default; `latex` keeps the old output. The `docx` extra now installs
  `pylatexenc`, which reads the LaTeX; without it, and for a formula that does not parse,
  the source is written as before.
- **`all2md grep` gains grep's `-q`, `-l`, `-c`, `-v` and `-w`.** `-q` prints nothing and
  answers by exit status, `-l` names each document with a match, `-c` counts matching
  lines per document (0 included), `-v` selects the lines that do not match, and `-w`
  matches whole words only. Piped input is now named `(standard input)`; it used to be
  shown as the raw bytes it held.
- **The PMC lane can score under a chosen layout mode.** `benchmarks.pmc score
  --layout-mode {enabled,disabled,auto}`, and a `layout_mode` input on the workflow's
  manual dispatch, convert the corpus under that `layout_analysis_mode` and record it in
  the payload's `parser_config`. The lane's policy, its scheduled runs and
  `reference.json` stay `enabled`; the other modes measure what layout analysis is worth,
  which PyMuPDF 2.0 makes the question behind what `auto` should mean.
- **`all2md view` browses a folder.** Given a folder or a quoted glob pattern
  (`all2md view ./docs -r`, `all2md view "reports/*.pdf"`), `view` starts a local server
  and opens a listing of every document it can convert, each converted when opened; the
  listing follows the folder as files change. The listing is generated even when the
  folder has a README, which rarely lists everything (`--index-page` shows the README or
  `index.md` instead). Images a document names by path now show, in `view` and `serve`
  alike, when they are inside the folder being viewed. `--recursive`, `--include-hidden`,
  `--port`, `--host`, `--poll-interval`, `--window` and `--cache` all work here.

### Changed

- **A reference template's styles are used, not written over.** With `template_path`,
  the DOCX renderer still gave code blocks and inline code their font, size and gray
  shading as direct formatting, which overrides any style, so a template's code styles
  never showed. Code is now styled only through its styles: the template's `CodeBlock`,
  or pandoc's `Source Code`, for blocks, and `Verbatim Char` inline; the `CodeBlock`
  style created for a document without one carries the font and shading itself. A
  template without Word's `Quote` style uses pandoc's `Block Text`, and one without the
  requested table style uses its `Table` (pandoc's) or `Table Grid` instead of leaving
  the table bare, so a pandoc reference document works as a template. `code_font` and
  `code_font_size` now default to None, like `default_font`: Courier New 10 for a blank
  document, the template's own otherwise, and a font named explicitly is set on the
  template's code styles. The DOCX parser reads `Block Text` paragraphs as quotes.
- **Links in DOCX output look like links.** They were written with Word's `Hyperlink`
  character style, which the blank document does not define, so Word drew them as plain
  black text. The style is now created when missing, blue and underlined as Word's own;
  a template's own `Hyperlink` style is kept.
- The README is reorganized around what you want to do: read documents in the terminal, convert them, use the Python API, search, chunk for RAG, connect an AI assistant over MCP, or check conversion fidelity. A "pick your path" table leads to each, an animated GIF shows `all2md read`, and links are absolute so they work on PyPI too. `scripts/make_readme_gif.py` re-records the GIF headlessly.

### Deprecated

- **`all2md serve` is deprecated; use `all2md view`**, which browses a folder or a glob
  the same way. `serve` still works in this release and prints a note; it will be removed
  in the next. Moving over: `view` opens the browser itself (drop `-B`), lists every
  document by default (pass `--index-page` where `serve` showed a README, and drop
  `--force-auto-index`), takes `--host`/`--port` in place of `--address`, and reads
  `[view]` in place of `[serve]`. The Windows folder context-menu entry now runs `view`;
  install it again to update one installed earlier.

### Removed

- **Python 3.10 is no longer supported; all2md needs Python 3.11 or later.** Python 3.10
  reached end of life on 2026-10-01, and PyMuPDF 2.0 already requires 3.11. The
  `tomli` and `typing_extensions` backports are gone from the core dependencies, so a
  bare install is four packages: `tomli-w`, `pyyaml`, `platformdirs` and `mistune`. The
  `tui` extra (`all2md read`) no longer needs a Python marker, and `check-deps read` no
  longer reports a minimum Python for it. CI tests 3.11 to 3.15.
- **`serve`'s upload form and `/api/convert` endpoint are removed**, with
  `--enable-upload`, `--enable-api` and `--max-upload-size`. They were marked
  development-only; `serve` now refuses those flags with an explanation. Convert from a
  program with the Python API or `all2md mcp`.

### Fixed

- **Markdown footnotes become Word footnotes, and task items keep their boxes, in DOCX
  output.** The DOCX renderer wrote a footnote reference as superscript `[1]` text and its
  definition as a `[1]: ` paragraph, and dropped a task item's box, so both were lost on
  the way through Word and back. A reference with a definition is now a real Word
  footnote: a `word/footnotes.xml` part with Word's separators and its "footnote text" and
  "footnote reference" styles, numbered by Word and set at the foot of the page. The note's
  content goes through the same rendering as the body, so its formatting, links (related
  from the footnotes part, where Word looks for them) and lists survive, and a template
  that brings its own footnotes keeps them and numbers after them. A label referred to
  twice gets a note at each reference; a reference with no definition, one inside a note
  (Word has no notes within notes) and a definition nothing refers to stay text, as before.
  A task item opens with the box Word's check box shows, ☐ or ☒, and the DOCX parser
  reads a list item that opens with ☐, ☑ or ☒ and a space back as a task item, which also
  reads Word's own check box content controls as tasks. Real check box content controls,
  which can be ticked in Word, are not written yet.
  ([#621](https://github.com/thomas-villani/all2md/issues/621))
- **The GitHub Action's description fits the Marketplace.** `action.yml` described the
  action in 164 characters, and GitHub Marketplace refuses listings at 125 or more.
- **Word equations read back as the LaTeX they are.** The DOCX parser read fractions,
  scripts and roots, but flattened the rest: brackets, matrices, `cases`, accents, bars,
  braces, named functions and limits lost their structure, and every sum or integral read
  as `\sum`, because the operator's character was looked for in the wrong place (an
  `m:nary` with none is an integral). Each OMML structure Word builds now has its LaTeX:
  `\left(`...`\right)` around a tall group and plain brackets otherwise, `pmatrix` and
  its siblings by bracket, `cases`, `aligned` or `gathered` equation arrays, `\binom`,
  `\hat`/`\widehat` and the other accents, `\overline`, `\underbrace{...}_{...}`,
  `\sin x`, `\lim_{x \to 0}`, `\operatorname`, `\boxed`, `\text`, and font styles
  (`\mathbf`, `\mathbb`, ...). Symbols are written as macros (`\alpha`, `\le`, `\to`)
  rather than left as Unicode, which LaTeX does not read in math, so `±` is now `\pm`.
  Equations the DOCX renderer writes come back unchanged.
- **`all2md grep` works line by line, as grep does.** Each section used to be searched as
  one flattened line, so `-A`/`-B`/`-C` added nothing, `-n` always printed 1, and a table
  came out as one run of words. Now each paragraph, list item, table row, heading and line
  of code is a line (a soft break in a Markdown or text source starts one), `-n` counts
  lines through the document, context lines are marked `N-`, and `--` separates runs.
  Headings, inline code and code blocks are searched; they were skipped. `-M 0` no longer
  truncates long lines. And the exit status follows grep: 1 when nothing matched (with
  nothing printed, where it used to print "No results found." and exit 0), 3 for an
  invalid regular expression.
- **HTML options passed as keyword arguments reach the HTML inside EPUB and CHM files.**
  `to_markdown("book.epub", base_url=...)`, or any of the 18 HTML options the EPUB and
  CHM options don't have themselves, was ignored with a warning on Python 3.11–3.13
  instead of going to their `html_options`. Those fields are annotated `HtmlOptions | None`,
  which two of the three paths that build nested options missed: they tested for
  `__origin__`, which `X | None` lacks before Python 3.14. The three paths now share one
  helper. The CLI was not affected.
- **PDF conversion keeps PyMuPDF below 2.0 until 2.0 is evaluated.** PyMuPDF 2.0
  (released 2026-10-19) bundles `pymupdf-layout`, which it imports on every
  `import pymupdf`. Installed beside 1.17.0, that turned the layout model on for every
  PDF under the default `layout_analysis_mode="auto"`, about fifteen times slower on a
  short document and with headings one level deeper, and installed a process-wide hook
  that reroutes `find_tables()` through the model. It also changes table and paragraph
  extraction on its own: about half the born-digital development corpus converts
  differently with layout off. The `pdf`, `pdf_layout` and `all` extras now require
  `pymupdf<2`; supporting 2.0, and what `auto` should mean once layout ships with every
  install, is follow-up work measured on the benchmark lanes.
- **`all2md serve` and `all2md edit` no longer warn about `attachment_mode` on Markdown
  files.** Both force base64 images so the page or editor shows them, and formats with no
  attachments (Markdown, plain text) drop the option. The drop printed "Keyword arguments
  were ignored: ['attachment_mode']" for an option the user never passed. The forced value
  is now marked as all2md's own, as `--package` and the MCP server already do.
- **`all2md view` shows what it used to drop.** Footnotes: the HTML renderer wrote the
  footnotes section only for a standalone page, so with any template (`replace`, `inject`
  or `jinja`, and so in `view` and `serve`) each `[1]` linked to a definition the page
  never had; the section now closes the content. Math: the page loaded no math library,
  so LaTeX showed as `$...$` source; `view` and `serve` now load KaTeX when a page has
  math and typeset exactly the renderer's math elements, so a dollar sign in prose stays
  text (offline, the source shows as before). Images: a DOCX's or PDF's pictures came out
  as `<img src="">`, because `view` left attachments at their default of alt text; it now
  embeds them, unless the config sets `attachment_mode`. And an image named by path
  (`![](img/a.png)`) broke once the page was written to a temporary file; `view` now
  embeds local images, reading relative paths against the source's folder.

### Security

- **The lockfile moves to certifi 2026.10.19 and mcp 1.30.0.** certifi drops the emSign
  root certificates whose intermediate keys were compromised (GHSA-6q48-6c7w-9gw2), and
  mcp fixes unbounded session growth in its streamable HTTP transport
  (GHSA-84m7-p3x7-pcfv). `uv.lock` pins only development and CI; an install from PyPI
  resolves its own versions, so upgrade certifi in your environment if it is older. The
  mcp advisory does not reach `all2md mcp`, which serves over stdio.
- **The OCR extras need Pillow 13.0.0 or later.** Pillow 13.0.0 fixes nine advisories in
  its JPEG, TIFF, GIF, EPS and PDF readers, one of them critical (a heap buffer overflow in
  `ImagingJpegDecode`). all2md's own use of Pillow only builds images from pixels PyMuPDF
  has already rendered, so it never reached those readers. But Pillow is also what the
  libraries we call use to open pictures embedded in documents, and documents are often
  untrusted, so `ocr`, `ocr-easyocr` and `all` now require `pillow>=13.0.0`. OCR on an
  older Pillow stops with a `DependencyError` that names the version it needs.

## [1.17.0] - 2026-10-14

### Added

- **CI gates per-format throughput, relative to the rest of the run.** A new
  `Throughput Gate` job runs the `tests/performance` suite twice and fails when one
  format is more than 30% slower than `benchmarks/throughput_baseline.json` *relative
  to the median of the other formats in the same pass*, in both passes. A variance
  study of 1,003 CI runs set the design: the ubuntu-latest pool has CPU classes about
  0.57x, 0.73x and 1.0x apart that move every format at once, so raw time cannot be
  gated, while relative to the run each format's noise is 1.5-4% and no CPU class
  shifts it by more than 9%. On those runs the gate caught an injected 1.5x slowdown
  of one format 99% of the time and 2x every time, raised no false alarm, and would
  have gone red on the 1.35-1.4x PDF slowdown that #380/#381 shipped in August. It
  cannot see a slowdown shared by every format, which looks the same as a slower
  runner. It blocks merges and releases; a deliberate slowdown re-records the
  baseline in the same PR (the job comment in `ci.yml` has the two commands).
  ([#183](https://github.com/thomas-villani/all2md/issues/183))
- **`all2md check-deps` reports features as well as formats.** A "Features" section
  says whether `all2md read` (the `tui` extra, Python 3.11+), `all2md mcp`, `--watch`,
  exact token counts in `all2md chunk` and `all2md search` can run, and names the extra
  that installs each one (`pip install "all2md[tui]"`). `all2md check-deps read` checks
  one feature, and `--json` output gains a `features` object.
- **`--files-from` takes input paths from a list, so a picker can drive any command.**
  `fzf | all2md read --files-from -` opens the document you pick in the terminal
  viewer, and `fzf -m --print0 | all2md grep invoice --files-from - --null` searches
  the ones you pick. The flag follows `tar -T` and `rsync --files-from`: one path per
  line from a file or `-` (stdin), `#` comments, and `--null` for NUL-separated lists
  from `find -print0` or `fzf --print0`. It works on the conversion and on `read`,
  `view`, `grep`, `search`, `report`, `lint`, `chunk`, `roundtrip`, `optimize`,
  `llm-minify` and `generate-site`. `read` takes the keyboard back from the terminal
  after reading the list from stdin. On the conversion it is the new name of
  `--batch-from-list`, which keeps working.
- **GitHub alerts are read and written.** A quote whose first line is `[!NOTE]`, `[!TIP]`,
  `[!IMPORTANT]`, `[!WARNING]` or `[!CAUTION]` (in any case) is now an admonition, with
  the same `admonition_type` metadata as RST, MkDocs and AsciiDoc ones, instead of a
  quote that opens with the marker as text. As on GitHub, a marker sharing its line with
  text, a quote holding only the marker, or another kind stays an ordinary quote, and
  `parse_admonitions=False` turns it off. GFM, the default flavor, writes an untitled
  admonition of those five kinds back as an alert, from any source: a README with alerts
  round trips unchanged, and an RST `.. warning::` becomes `> [!WARNING]`. A titled
  admonition keeps its title as the bold label, since alerts have none, and other flavors
  keep the label too (`markdown_plus` still writes `!!!`). Flavors gain
  `supports_github_alerts()`.
- **all2md is listed in the [MCP Registry](https://registry.modelcontextprotocol.io/)**
  as `io.github.thomas-villani/all2md`, and each release updates the listing. A release
  job publishes `server.json` after the PyPI upload. It first waits for PyPI to serve the
  new version with the README's ownership marker, which the registry checks. The entry
  offers two ways to install: the PyPI package through `uvx`, and the `.mcpb` bundle
  attached to the GitHub release, with its SHA-256 checksum. Releases already in the
  registry, and older releases that have no `server.json`, are skipped rather than
  failed.
- **`all2md mcp`** runs the MCP server, the same server and options as `all2md-mcp`.
  Clients that install servers from the MCP Registry can only launch a package's own
  executable (`uvx all2md@<version> <args>`), so the server must be reachable through
  `all2md` itself. A `server.json` at the repository root describes the registry entry:
  it installs the server with the same format extras as the `.mcpb` bundle, and the
  version bump keeps it in step with each release.
- **The terminal renderer reports where things land.** `TerminalRenderer.layout()`
  lays a document out once and returns the text together with the line of every
  heading and footnote definition and the line and columns of every link and
  footnote reference, groundwork for the interactive viewer. `heading_positions()`
  now comes from the same pass and includes nested headings (in quotes, lists and
  footnotes).
- **`--extract`, `--outline`, `--slice` and the line windows draw with the terminal
  renderer under `--rich` too.** An extracted section, a slice, or a `--head`/`--tail`/
  `--lines`/`--extract line:` window now shows footnotes, task lists, math and admonitions
  as `rcat` does for a whole document. The outline is a nested list of the headings with
  their formatting, and a slice's "next slice" hint is a dimmed last line instead of an
  HTML comment. Line windows are still chosen from the Markdown rendering, so their numbers
  agree with `--outline --line-numbers`.
- **`rcat` and `--rich` draw the document itself, not Markdown text.** A new `terminal`
  renderer builds rich output straight from the parsed document. The old path rendered
  Markdown and let `rich.markdown` parse it again, so footnotes, math, task lists,
  definition lists, admonitions and GitHub alerts printed as raw syntax, underline
  vanished, and display math lost the backslash in `\,`. Now footnotes are numbered and
  collected at the end, math is verbatim (display math in a box), task items show ☑/☐,
  definitions are indented under their term, admonitions are titled panels colored by
  kind, and sub/superscripts use Unicode where they can. The `--rich-*` flags and the
  `[rich]` style table keep working, with new names for the new elements (`math`,
  `footnote`, `admonition.warning`, ...). It is also an output format: `--to terminal`
  writes ANSI text, and `--terminal-renderer-color-system none` writes plain text.
  With `--line-numbers` the numbered Markdown source is printed unstyled, since the
  numbers count its lines. In the `[rich]` table, a dotted element name such as
  `"item.bullet"` now gets the `markdown.` prefix, as the configuration docs always said
  it did.
- **Math in the terminal can be shown as Unicode text.** `--math unicode` (for `rcat`,
  `--rich` and `all2md read`; `TerminalRendererOptions.math_mode`, `ALL2MD_MATH`, `math`
  in the `[read]` config section) writes formulas with Unicode symbols, superscripts and
  subscripts instead of their LaTeX source: `\alpha^2 + x_i` reads `α² + xᵢ` and
  `\frac{a+b}{2}` reads `(a+b)/2`. Display math lays out the rows of `aligned`, `cases` and
  matrices on lines of their own, with tall brackets around a matrix. Nothing is dropped: a
  character Unicode cannot raise or lower keeps its `^` or `_`, and an unknown macro is
  kept as written. It needs `pylatexenc` (the `latex` extra); `latex` stays the default.
- **`all2md read` opens a tree of a folder's documents.** Given a folder, a glob pattern
  or several files (or nothing, on a terminal: the current folder), the viewer starts on a
  file tree of the documents this installation of all2md can read there (a format whose
  parser needs a package that is not installed is left out); Enter opens one, and `t` goes
  back to the tree with that file marked. Hidden, symlinked and tool folders
  (`node_modules`, `__pycache__`, `venv`, `site-packages`) are skipped, by a pattern's
  `**` too unless the pattern names them, and the tree stops at 5,000 files. The status bar names the key that shows the keys (`?`), and
  `all2md read --help` lists them all.
- **The groundwork for the terminal viewer (`all2md.tui`).** `DocumentLayout` lays a
  document out at whatever width the terminal has and keeps the last few widths. It
  answers what the viewer needs: the outline, which section a line is in, the next
  and previous heading, the links on screen, where a `#fragment` link or footnote
  reference jumps to, and where to scroll after a resize. Fragments match
  GitHub-style heading anchors and explicit heading ids. `all2md.tui.keys` holds the
  key presets as data: a default preset, and a `vim` one that adds the keys of less
  and vim. Neither needs Wijjit, which the viewer itself will. The terminal
  renderer's `HeadingPosition` gains an `anchor` field with the heading's explicit
  id.
- **`all2md read` (and `rcat -i`): an interactive viewer in the terminal.** The document
  scrolls in one pane beside an outline, with a status bar showing the section and the
  position; `[`/`]` move between headings, `l` lists the links on screen, `?` shows the
  keys, and `--keys vim` adds the keys of less and vim. Links to a heading or a footnote
  move the viewer (Left or Backspace goes back); any other link is shown, and `y` copies
  it, but it is never opened. The view keeps its place when the terminal is resized, and
  `all2md read -` reads the document from stdin. Needs the new `tui` extra
  (`pip install 'all2md[tui]'`, Wijjit, Python 3.11 or later); `rcat` without `-i`
  works as before, and `rcat --help` points to the viewer.

### Changed

- **`pip install "all2md[mcp]"` gives a server that reads documents.** The `mcp` extra
  used to install only FastMCP, and core all2md has no format parsers. A server
  installed with it alone read plain text and nothing else, not even Markdown. Its
  default search mode also failed, because `rank-bm25` was missing. The extra now
  includes the `pdf`, `pdf_render`, `docx`, `html`, `xlsx`, `pptx`, `epub`, `rst`,
  `markdown` and `odf` extras and `rank-bm25`: the set the `.mcpb` bundle already
  installed, which now just says `all2md[mcp]`, as the MCP Registry entry does. This
  brings in PyMuPDF, which is AGPL-licensed, as `all2md[pdf]` and `all2md[all]` already
  do. The noncommercial `pymupdf-layout` stays out.
- **A plain `pip install all2md` reads Markdown.** `mistune` moved from the `markdown`
  extra into the core dependencies, so `all2md README.md`, `all2md view` and
  `all2md read` work on a bare install. It is pure Python with no dependencies of its
  own. The `markdown` extra still exists, so `all2md[markdown]` install lines keep
  working. The quick start no longer claims the base install reads HTML and images.

### Deprecated

- **`--no-rich-hyperlinks` (and `ALL2MD_RICH_HYPERLINKS=false`).** Links are no longer
  clickable unless `--clickable-links` makes them so; the old flag still works and forces
  `none`.

### Fixed

- **`block_structure_similarity` no longer scores content-free output 1.0, and no longer
  reads as a block-count ratio.** The benchmark dimension compared the two block-kind
  sequences by edit distance and never looked at the text under a block, so one block of
  anything on a one-block page scored a perfect 1.0 — one slide reproducing 7% of its text
  did. And because an edit distance is at least the length difference, the score could
  never exceed the ratio of the two block counts: OmniDocBench annotates a whole list as one
  region where all2md emits a block per item, so most of what it measured was two
  definitions of a block disagreeing. Each block is now located in the other side's text
  and must clear the identification floor reading order adopted in #246 — half its
  characters aligned — before its kind counts; its aligned characters vote for the kind of
  the block they landed in, and the score is the F1 of kinds matched in both directions.
  Splitting or merging blocks of one kind is free; a title emitted as body text, or a table
  recovered as a paragraph, is still charged. Display equations carry no text to locate and
  are left to the formula dimensions. The OmniDocBench oracle schema moves to 8 with a
  re-recorded baseline, and the PMC lane's oracle version to 4. The dimension stays ungated
  in both lanes until it has been measured against the wrong-page and mutation controls.
  The PMC lane's mutation controls also pair each kind with its own text past a display
  equation, which they previously misaligned.
  ([#256](https://github.com/thomas-villani/all2md/issues/256))
- **The GitHub Action's Quick Start workflow works as written.** It set
  `report-fail-under` on Markdown files, which have no confidence detector, so the gate
  refused the run with exit code `2` (it refuses any threshold that could only ever pass).
  The docs now gate Markdown on round-trip fidelity alone, show the confidence check
  separately for PDFs, and explain both scores before the first example. The README
  links to the action from its header.
  ([#186](https://github.com/thomas-villani/all2md/issues/186))
- **AsciiDoc admonitions are admonitions everywhere, in all three of their forms.** The
  AsciiDoc parser marked `[NOTE]` with a `role`, where the RST and MkDocs parsers write
  `admonition_type` and `admonition_title`, so an AsciiDoc note or warning reached every
  other format as a plain quote with its label gone. It now writes the same keys (the
  contract is documented on `BlockQuote`), and it reads the two forms it used to miss:
  the paragraph form `NOTE: text`, which most AsciiDoc uses and which was read as an
  ordinary paragraph with "NOTE:" in it, and `[WARNING]` above a `====` block, which was
  read as an example block. A `.Title` above an admonition, before or after the label,
  becomes its title. The Markdown renderer now labels an admonition from any source
  (`> **Warning:** ...`), not only RST and MkDocs ones, and on a flavor with admonitions
  (`markdown_plus`) writes every one natively as `!!! warning`.
- **No more "Keyword arguments were ignored" from the CLI's own modes.** `--outline`,
  `--extract`, `--slice`, `--head`/`--tail`/`--lines`, `--collate`, `--split-by` and
  `--merge-from-list` parse to an AST and render it in two steps, and they passed every
  option to both. Each step warned about the other's options, so
  `all2md guide.md --to man --man-renderer-section 8 --head 3` warned about `section`.
  Parser options now go to the parser and renderer options to the renderer.
- **`all2md config generate` no longer writes a config that breaks conversion.** The
  template included the Markdown renderer's internal `_unsupported_inline_mode_was_explicit`
  field, so every later conversion in that directory failed with "unexpected keyword
  argument". Fields a constructor does not take, and private fields, are now left out.
  A config generated by an earlier version still has the line; delete it, or generate
  the file again.
- **A DOCX template keeps its own body font, and `.dotx` templates are accepted.**
  The renderer set the Normal style to Calibri 11 on every render, so a template's
  Georgia 12 came out as Calibri 11, the very styling the template was passed for.
  `default_font` and `default_font_size` now default to unset: a blank document still
  gets Calibri 11, a template keeps its own, and a font you name still wins. A Word
  template (`.dotx`) passed as `template_path` was refused with "is not a Word file";
  it is now read as a template.
- **`ALL2MD_<OPTION>` environment variables now set converter options.** Each
  variable was read into the command-line default and then dropped, because only
  flags typed on the command line reached the options; `ALL2MD_PDF_PAGES`,
  `ALL2MD_ATTACHMENT_MODE` and the rest did nothing. They now apply as documented:
  above the built-in defaults, below a config file and explicit flags.
  `ALL2MD_FORMAT` and `ALL2MD_STRICT_ARGS`, which were never read, work too. A value
  that is not valid (a boolean that is not `true`/`false`/`1`/`0`/`yes`/`no`/`on`/`off`,
  a choice not on the list) is ignored with a warning instead of quietly becoming
  `false` or being passed through.
- **`--extract` takes a section's subsections with it.** Extracting `Introduction`
  stopped at the next heading of any level, so a section that opens with a
  subheading came back as its heading alone. A section now runs to the next heading
  at its level or above, in `--extract` (with or without `--line-numbers`), in
  `extract_sections()` and in the MCP tools that use it. Selecting a section together
  with one of its own subsections (`#:2-3`) no longer repeats the subsection.
- **The MCP setup docs install a server that can read documents.** The README and the
  MCP guide said `pip install "all2md[mcp]"`, but that extra adds only the server. With
  it alone, the server reads plain text and nothing else, not even Markdown. The docs
  now recommend `all2md[all]`, or `[mcp]` combined with the format extras you need.
- **The MCP `read_document_as_markdown` tool returns Markdown again under fastmcp 3.**
  fastmcp 3 derived an output schema from the tool's `-> list` annotation, so the
  Markdown reached the client as a JSON-encoded list (`["# Title\n\n..."]`), and with
  `include_images` the call failed output validation. The tool now declares no output
  schema and returns MCP content blocks itself: the Markdown as a text block, then an
  image block per image. The `[mcp]` extra now needs fastmcp 2.11.3 or later, the
  oldest release that installs alongside current `mcp` and `pydantic`.
- **The MCP server reports all2md's version in its handshake.** `serverInfo.version`
  in the `initialize` response was fastmcp's own version (for example `3.4.2`), because the
  server never passed one. Clients and registry listings show this field. The `mcp`
  extra now requires `fastmcp>=2.9.0`, the first release that accepts a version, up from
  `>=2.0.0`.
- **Content without a filename is detected better: HTML fragments are HTML, and a
  `#` comment alone is not TOML.** `echo "<p>V1</p>" | all2md -` printed the tags as
  plain text, because only a whole page (`<!DOCTYPE html>`, `<html>`) was recognized;
  content that opens with an HTML element and closes it is now read as HTML, asked
  last so a Markdown README that opens with `<p align="center">` stays Markdown. And
  `echo "# Test" | all2md -` came back in a TOML code block, since comments alone are
  a valid, empty TOML document; TOML now needs at least one key.
- **The Org parser reads nested lists.** A sub-item is marked only by its indentation,
  and the parser stripped each line before reading its marker, so a nested bullet came
  back as a sibling of its parent and a nested numbered item was folded into the
  parent's text (`parent 1. child`). A nested list of either kind now stays under its
  item, text after a nested list returns to the parent, and bullets followed by
  numbered items at the same level read as two lists.
  ([#570](https://github.com/thomas-villani/all2md/issues/570))
- **`--line-numbers` with `--rich` keeps one numbered line per line.** Rich's
  Markdown reader reflowed the numbered source (and the numbered `--outline`) into a
  single paragraph; the numbered Markdown is now printed as it is. `--to terminal --rich`
  no longer passes the already-styled output through a syntax highlighter, which broke its
  layout.
- **Attachment names are logged escaped.** `sanitize_attachment_filename` and the
  attachment helpers logged an untrusted name as it was, so a lone surrogate (which
  `surrogateescape` decoding produces) made the log record unencodable and broke the
  handler writing it, and a control character reached a terminal showing the log. They
  now log the name's `repr`.
- **The terminal renderer draws a document's control characters as nothing.** The
  renderer behind `--to terminal`, `--rich` and `rcat` removes the C0 controls other than
  tab and line feed, DEL and the C1 controls from text, headings, alt text and link
  targets before drawing, with the same tree-wide pass the DOCX and EPUB renderers use for
  characters XML cannot carry. (Unstyled output to a terminal shipped in 1.16.1.)

### Security

- **Links in `rcat`, `--rich` and `all2md read` are no longer clickable by default, and
  always show where they go.** A terminal hands a clicked link (OSC 8) to whatever program
  the operating system registers for its scheme, and every link was clickable, so one
  Ctrl+click on a link in an untrusted document could open a `file:` path or start an
  application's handler (`ms-msdt:`, `vscode:`, ...); the text could also name a different
  site than the target. Now no link is clickable unless `--clickable-links` says so:
  `web` for `http` and `https`, `all` for every scheme (only for documents you trust). Set
  it with `ALL2MD_CLICKABLE_LINKS`, or in the `[read]` config section; `--to terminal`
  takes `--terminal-renderer-clickable-links`. Whatever the setting, an external link's
  target follows its text, shortened in the middle of its path but never in its host,
  unless the text already is the target. **This changes the default:** to click web links
  as before, pass `--clickable-links web`.
- **Releases publish the files CI tested, and every publish path checks CI.** A new
  CI job builds the sdist and wheel once, runs `twine check --strict`, installs the
  wheel alone into a clean environment and smoke-tests it (bare, then with
  `[markdown,docx]`), audits the resolved dependencies with `pip-audit` (blocking on
  release tags), and uploads the result; `release.yml` publishes that artifact rather
  than rebuilding. Publishes from a UI-made release or a manual dispatch now refuse a
  commit without a successful CI run. The release job also requires the quality-gate,
  format-benchmark and package jobs, and fails while the latest scheduled corpus,
  DOCX ledger or OmniDocBench run is red. The PyPI publish action is pinned to a
  commit, and changelog fragments are checked on every PR.

## [1.16.1] - 2026-10-06

### Fixed

- **Document output shown in a terminal no longer carries the document's control
  characters.** `--rich` output (Markdown and other targets) and unstyled output written
  to a terminal or the pager now remove the C0 controls other than tab and line feed,
  DEL and the C1 controls from the document text first. Output to a file or a pipe is
  left exactly as converted.

## [1.16.0] - 2026-10-05

### Added

- **benchmarks/libreoffice: real DOCX files, scored against what Word shows.**
  LibreOffice's Writer regression corpus (1,526 `.docx`, many attached to bug reports)
  is read by all2md and compared, as word multisets, with Word's own reading of each
  file over COM: main story, notes and text-box stories. It is the noisy counterpart to
  the scripted `benchmarks/docx` lane, and its first reading opened the DOCX fix stream
  of #531-#538 (export words missed 3,908 → 657, 267 of them math glyphs that all2md
  writes as LaTeX). `python -m benchmarks.libreoffice sweep` reads the corpus from a LibreOffice
  checkout, `compare` scores a sweep and, with `--against`, lists every file two sweeps
  read differently, which is how a reader change is judged. A manual instrument: no CI
  step. The Word reading is committed, dated and digest-pinned, since taking it needs
  Word; `word` re-records it.
- **`all2md.utils.cfb.CfbReader`: read the streams of an OLE2 (CFB) container with the
  standard library.** The groundwork for reading Word 97-2003 `.doc` and PowerPoint
  97-2003 `.ppt` files without a new dependency. It lists every stream and storage and
  reads a stream whole, from regular sectors or the mini stream, in version 3 (512-byte)
  and version 4 (4096-byte) containers, DIFAT sectors included. Every chain, size and
  index comes from the file, so each is checked first: a chain that loops, leaves the
  FAT, ends early or points past the end of the file, and a stream claiming more bytes
  than the file holds, raise `MalformedFileError`, and a file cut short never reads back
  as zero-padded data. Format detection (`sniff_cfb_kind`) now uses the same reader. On
  Word, PowerPoint and Outlook files made over COM, every stream reads byte for byte as
  olefile reads it, and 3,000 mutated copies raise nothing but `MalformedFileError`.
- **Word 97-2003 documents (`.doc`) are read, with the standard library.** The new `doc`
  parser reads the binary format directly: no Word, LibreOffice or extra package. It
  reads all the text, using the piece table (fast-saved files included, cp1252 and
  UTF-16 pieces, characters outside the BMP):
  - the body, with field results and `HYPERLINK` fields as links;
  - footnotes and endnotes, as footnote definitions referenced where their marks stand;
  - comments, with their author;
  - text boxes, after the paragraph that anchors them;
  - page headers and footers (`include_headers_footers`).

  Text deleted with tracked changes is hidden, as the DOCX parser's default policy hides
  it. Title, author, keywords and dates come from the summary information. Encrypted
  files raise `PasswordProtectedError`, and Word 6/95 files raise a `FormatError` that
  says so. On 191 files from LibreOffice's DOCX regression corpus saved as `.doc` by
  Word, the words read match those the DOCX parser reads from the originals except 99 of
  9,906. Those 99 are equations, generated list numbers, and footnotes the `.docx` never
  referenced. Formatting is not read yet: headings, tables and lists come back as
  paragraphs, a table's cells one paragraph each.
- **Detection routes CFB containers by their streams before their extension**, so an
  Outlook message named `report.doc` still reads as a message. **MIME-type matches are
  now checked by content, as extension matches are**, so a `.doc` that holds RTF or HTML
  goes to that parser.
- **Man pages: a parser for the man(7) macros.** `all2md ls.1` reads Unix manual pages
  directly, with no roff installation: `.TH` becomes the title, date and section
  metadata (and an `LS(1)` heading, which `--man-no-title-heading` turns off), `.SH`
  and `.SS` become headings, `.TP` and tagged `.IP` paragraphs become definition lists,
  `.IP` bullets and numbers become lists, `.RS`/`.RE` nests them, `.nf` and `.EX`
  regions become code blocks, `.UR`/`.MT` become links and simple `tbl` tables become
  tables. The font escapes and macros map to bold, italic and code. Extensions `.1` to
  `.9` and `.man` are confirmed by content (the first macro must be `.TH`), so a rotated
  `app.log.1` still reads as plain text, and a page with any other extension, such as
  Perl's `.3pm`, is found by content alone. The preamble pod2man writes before `.TH`
  (conditionals, string and macro definitions) is read rather than printed. Not yet:
  mdoc(7) pages (`.Dd`/`.Sh`) and `.so` includes (reported, not followed). Gzipped pages
  (`ls.1.gz`) read through the single-compressed-file fix below.
- **Write man pages.** `all2md README.md --to man` (or `from_ast(doc, "man")`) renders any
  document as a man(7) page that `man`, `groff -man` and `mandoc` display. A leading
  `# LS(1)` heading or the title metadata fills `.TH`, with the date, source and manual
  taken from the metadata or the new `ManRendererOptions` (`section`, `date`, `source`,
  `manual`, `uppercase_section_headings`). The next two heading levels become `.SH` and
  `.SS`. Lists become `.IP`, definition lists `.TP`, code `.EX`/`.EE`, links `.UR`/`.UE`
  and tables tbl, with column and row spans. Text is escaped for roff: `\e`, `\-` for
  options, `\&` before a leading `.` or `'`, and `\[uXXXX]` outside ASCII, so groff needs
  no preconv. Reading a page and writing it back reproduces the same document: six real
  pages (CPython's `python.1` and man-pages' `open.2`, `ldd.1`, `ascii.7`, `printf.3`,
  `signal.7`) convert to identical Markdown either way, and the output passes
  `groff -ww` without a warning.
- **PowerPoint 97-2003 presentations (`.ppt`, `.pps`, `.pot`) are read, with the standard
  library.** The new `ppt` parser reads the binary format directly: no PowerPoint,
  LibreOffice or extra package. It follows the edit chain, so an incrementally saved file
  reads as last saved, and reads each slide's text boxes in drawing order, including the
  placeholder text older versions of PowerPoint keep in the slide list:
  - the title, as a level 2 heading;
  - body placeholders, as bullet lists nested by indent level, and other text as paragraphs;
  - hyperlinks, as links, and slide number fields, as the slide's number;
  - speaker notes and review comments.

  The options and their defaults are the PPTX parser's (`PptOptions`). Title, author and
  dates come from the summary information. Encrypted files raise `PasswordProtectedError`.
  On 416 of LibreOffice's Impress test decks saved as `.ppt` by PowerPoint, the words
  read match those the PPTX parser reads from the originals except 684 of 4,810. Of
  those, 653 are not in the `.ppt` at all: PowerPoint saved charts as embedded objects and
  WordArt and multi-column text as pictures. Character formatting, numbered lists, tables
  and pictures are not read yet.
- **The Outlook parser's error for a `.doc` or `.ppt` now names the format that reads it**,
  instead of saying all2md cannot read the file.
- **`-r` is short for `--recursive` in `grep`, `search`, `lint` and `generate-site`**, as it
  already was for `all2md` itself and `serve`. `all2md grep -r "deadline" contracts/` works as
  `grep -r` does; `lint` keeps `-R` too.
- **The round-trip fidelity gate now also runs through man pages.**
  `python -m benchmarks.roundtrip --via man` sends each corpus document through a man
  page and back (`md -> AST -> man -> AST -> md`), and CI runs it beside the direct pass.
  Every document is a fixed point through man. A per-format profile in
  `benchmarks/roundtrip/via.py` projects man's inherent losses out of the HTML
  comparison: code languages, strikethrough, h4-h6, images, math markup and the like.
  The remaining failures are ratcheted in `MAN_EXPECTED_FAILURES`. Two are inherent
  (footnotes, raw HTML). Four are man-parser defects, each now visible: nested
  emphasis splits into runs, nested lists turn loose, task markers stay text, and
  links in table cells break.

### Fixed

- **docx: a table nested in a table cell is read.** A cell was read as its own
  paragraphs only, so a table inside it vanished with every word it held, and so did a
  text box anchored in a cell. A table cell holds inline content, so a nested table's
  cells are now read in place as lines of the outer cell, row by row with merged cells
  read once, and a box follows the paragraph that anchors it. Nesting is capped at 30
  levels, about where Word itself gives out: a deeper table is read as a flat run of its
  paragraphs without recursion, so a hand-crafted file nested to the XML parser's limit
  still reads in linear time and nothing is dropped. On LibreOffice's Writer regression
  corpus, the words missed fell from 1,786 to 781.
- **docx: text boxes are read.** The parser never looked inside `w:txbxContent`, so
  every word in a text box, shape or grouped drawing was dropped. A box's paragraphs,
  tables and pictures are now read as ordinary blocks placed right after the paragraph
  that anchors it, and a box inside a box follows its own anchor. Word writes a modern
  box twice, as a DrawingML shape and a VML fallback; only one copy is read, and a
  picture inside a box is no longer also collected by its anchor. On LibreOffice's
  Writer regression corpus, the words missed in text boxes fell from 2,359 to 316;
  most of the rest are boxes inside table cells, which are read with nested tables.
- **docx: an XML comment or processing instruction in the package no longer fails the
  whole document.** Word ignores `<!-- ... -->` and `<?...?>` nodes wherever they sit,
  but the parser took every child's tag for a string, and lxml gives these nodes a
  function instead. A comment between body blocks, inside a paragraph, or in
  `numbering.xml` raised `AttributeError` or `TypeError`. Three files in LibreOffice's
  Writer regression corpus that Word opens failed this way; all three now read.
- **docx, epub: a control character in the text no longer fails the whole document.**
  PDF text layers routinely carry C0 control characters (a glyph whose font encoding maps
  nowhere), and lxml refuses any string holding one, so PDF → DOCX failed outright on 18
  of the 66 articles in the PMC development corpus. Both renderers now drop characters
  XML 1.0 cannot carry, from every string in the tree (text, alt text, URLs, captions,
  metadata), and log a warning with the count. The input AST is not mutated. The shared
  helper is `all2md.ast.transforms.remove_xml_illegal_characters`. ODT, ODP and PPTX were
  already safe.
- **docx: figure and table captions survive a round trip.** The renderer wrote a
  caption as a plain centered italic paragraph and dropped `Table.caption` entirely, and
  the parser never built a caption, so PDF → DOCX kept 0 of the 95 figure captions in
  the PMC development corpus as captions. Captions are now written in Word's built-in
  Caption style (the one Insert Caption applies): below a figure, above a table, below
  an image that carries its own caption. The parser pairs a Caption-styled paragraph
  with the images or table beside it, following Word's placement conventions; one with
  nothing beside it becomes a caption-only figure. Inside a captioned figure an image no
  longer prints its alt text as a second line, and every picture now carries its alt
  text in its description, where Word and the parser read it. A template without the
  Caption style still gets the italic line.
- **docx: an image's alt text is kept when its picture cannot be embedded.** The renderer
  returned early on an image with no URL, which is how `attachment_mode="alt_text"`
  carries one, and printed nothing when a picture failed to load, so the alt text the
  Markdown renderer keeps (`![A cat]()`) was dropped from the DOCX. An uncaptioned image
  now prints its alt text below where the picture is or would be, whether or not the
  picture was embedded, and a caption is written even when the picture is missing.
- **docx: nested and adjacent lists survive a round trip.** The renderer gave every list
  item the one "List Bullet" or "List Number" style whatever its depth, so a nested list
  flattened into its parent, and every numbered list shared that style's numbering, so
  Word carried the count on from one list into the next and two adjacent lists read back
  as one. A nested list now takes Word's style for its depth ("List Number 2",
  "List Bullet 3", ...), created when the template lacks it, and each numbered list gets
  a numbering instance of its own that restarts at the list's start, so a list starting
  at 4 prints 4. The parser now counts a list paragraph at the level its numbering
  names, as Word does, rather than at the depth its style or indent implies, which kept
  a nested list's start from reading back.
- **A `.doc` whose FIB counts run past the end of the stream raises `MalformedFileError`**,
  not a raw `struct.error`. The counts of the FIB's three arrays come from the file, and the
  `.doc` parser's mutation test found a damaged `csw` that pointed past the end. A further
  40,000 random mutations of builder-made and Word-saved `.doc` and `.ppt` files raised only
  all2md errors.
- **docx: two tables in a row stay two tables in Word.** The renderer wrote adjacent
  tables with nothing between them, and Word shows two tables that touch as one, so
  a 13 × 14 table followed by a 13 × 13 one opened as a single 26 × 14 table. The
  DOCX parser read them back as two, so only Word saw the join. The renderer now keeps
  an empty paragraph between them, as Word itself does. A caption or any other block
  between two tables already separates them and adds nothing. Found by the PDF → DOCX
  Word read-back (`benchmarks.pmc word`): 5 pairs in 5 of 66 development-corpus
  articles.
- **docx: each bullet list is its own list, in Word and when read back.** Every bullet
  list the renderer wrote shared the "List Bullet" style's numbering instance, so Word
  treated all of a document's bullets as one list: restarting it or converting it to
  numbers changed every bullet list at once. And two bullet lists in a row read back
  as one. The renderer now gives every list, bulleted or numbered, a numbering instance
  that restarts, which is what makes Word see a new list. The parser now splits two
  runs of bullets where Word does: where the second run's instance restarts or uses
  another definition. Runs on instances that share a definition with no restart
  remain one list, as in Word. Found by the PDF → DOCX Word read-back
  (`benchmarks.pmc word`): 176 bullet lists in the development corpus were merged in
  Word.
- **docx: Word numbers figure and table captions.** Captions carried Word's Caption
  style but their numbers were plain text, so Insert Table of Figures and
  cross-references found nothing. A caption's number is now the `SEQ Figure` or
  `SEQ Table` field Word's Insert Caption writes, with the printed number as its cached
  result, so the text reads and parses back unchanged. Word renumbers these fields 1, 2,
  3 when fields update, so a field is written only where that changes nothing: a plain
  integer after "Figure", "Fig." or "Table" that continues the label's sequence. After a
  break (a figure printed only as a graphic, "Figure S1", "Figure 1A", "Table 1.2"), that
  label's later numbers stay text. On a 12-article PMC subset, 24 of 29 captions get a
  field, and updating every field in Word changes none of the 29.
- **docx: rendered documents no longer open in Compatibility Mode.** python-docx's
  default template sets Word 2010's compatibility mode (14), so Word opened every
  document the renderer wrote with "[Compatibility Mode]" in the title bar and its
  newer layout rules off. The renderer now writes mode 15, the one Word gives a document
  it creates. This turns on Word 2013's layout rules, so line breaking and table layout
  can shift slightly. A template passed as `template_path` keeps its own mode, and gets
  15 only if it sets none. Found by the PDF → DOCX Word read-back (`benchmarks.pmc
  word`): all 66 development-corpus documents opened in mode 14.
- **docx: a package that names a part it does not contain is read instead of
  rejected.** python-docx loads every part the package's relationships reach as it
  opens the file, so one relationship to a missing footer, font table, numbering part
  or image -- or an internal bookmark written as if it were a file -- failed the whole
  document with `MalformedFileError`. Word opens these files and shows what is there.
  When an open fails, the parser now rebuilds the package in memory without the
  relationships to missing parts, logs a warning naming them, and reads it again; the
  missing part simply reads as absent. A sound package never takes this path, and one
  the repair cannot help still reports its original error. Sixteen files in
  LibreOffice's Writer regression corpus that failed now read.
- **docx: Strict Open XML documents are read instead of rejected.** A file saved as
  "Strict Open XML Document" names its namespaces and relationship types under
  `http://purl.oclc.org/ooxml/` rather than `http://schemas.openxmlformats.org/`, so
  python-docx found no main document and the parser raised `MalformedFileError`. When
  an open fails, the parser now renames the Strict names to their Transitional
  equivalents in memory and reads the package again; the elements themselves are the
  same in both. A Transitional package never takes this path. The seven Strict files
  in LibreOffice's Writer regression corpus that Word opens now read, and match Word's
  text.
- **docx: heading levels survive a round trip when the leading H1 is not the title.**
  The renderer writes a leading H1 in Word's Title style and moves the headings after
  it up one level, and the parser undoes that shift when the title leads. Two shapes
  broke it:
  - **A second H1.** It was written as "Heading 1", the same as the old H2s, so H1 and
    H2 came back as one level.
  - **A picture ahead of the H1.** A journal logo counted as an empty spacer when
    writing, but is content when reading back, so the shift was not undone and every
    heading came back a level too high.

  Title promotion now applies only when the leading H1 is the document's only top-level
  H1 and nothing but blank paragraphs comes before it. Found by the second full reading
  of the PDF → DOCX re-parse ledger (PMC10000026.1, PMC8000039.1).
- **docx: text inside `w:dir`, `w:bdo`, `w:smartTag` and `w:customXml` is read.** Each
  of these wraps ordinary runs to set their direction (Word writes `w:dir` and `w:bdo`
  around Arabic and Hebrew text), tag a recognized name or date, or bind them to a
  custom schema, and each put its runs one level below where the paragraph reader
  looked, so the text vanished from the middle of its sentence. A block-level
  `w:customXml` hid a whole paragraph, table, row or cell the same way. They are now
  unwrapped on the element tree before reading, as content controls already were; the
  wrapper's own properties are dropped, and right-to-left text is written in the reading
  order Word stores it in. On LibreOffice's Writer regression corpus one Arabic file had
  lost all 71 of its words, and the words missed overall fell from 781 to 653.
- **`grep` and `search` skip a file they cannot read and search the rest.** One file in a
  folder whose format needed a missing optional dependency (a `.chm` without pychm, say),
  or that was damaged or encrypted, ended a recursive `all2md grep` with exit 2 and no
  results at all. Like `grep`, both commands now print `all2md grep: FILE: skipped: REASON`
  on stderr for that file and search the others. A run in which every input fails still
  fails as before. `SearchService.build_indexes(..., skip_errors=True)` does the same for
  the Python API and records what it left out in `service.skipped`; its default is
  unchanged.
- **Man page lists with nested lists stay tight.** A list item holding a nested list
  (`.IP` text followed by `.RS` … `.RE`) made the whole list loose, so `- a` with
  `  - b` written to a man page and read back gained a blank line between every
  item. A nested list no longer loosens its item; a second paragraph or a code
  block still does.
- **Man pages keep nested bold and italic.** `\fBbold with \f(BIitalic\fB inside\fR`
  came back as three siblings (bold, bold-italic, bold), so `**bold with *italic*
  inside**` written to a man page and read back lost its nesting. Font runs are now
  nested: the longest bold or italic stretch becomes the outer node, with italic
  outside on a tie as CommonMark nests `***x***`. Constant width inside bold or italic
  (`\f(CB`, `\f(CI`, `\f[CBI]`) is now read as code inside that formatting instead of
  dropping it.
- **Three man page parser edge cases.** `.ig XX` now skips up to `.XX`, as roff does,
  instead of stopping at the first `..` and printing the rest of the ignored block.
  Numeric character references outside Unicode (`\[u110000]`, `\[char1114112]`,
  `\N'99999999'`), surrogates (`\[uD800]`) and `\N'…'` with a non-ASCII digit raised an
  unhandled error; they now read as U+FFFD. The NAME section's description keeps
  formatted words: `foo \- list \fBall\fR files` gave "list  files".
- **Man page task items read back as tasks.** man has no checkboxes, so the man
  renderer writes a task item as `[ ] text` or `[x] text`. The parser now reads a
  leading `[ ]`, `[x]` or `[X]` marker on a list item as its task status, as
  GitHub-flavored Markdown does, so `- [x] done` survives a man round trip instead of
  coming back as the literal text `\[x\] done`.
- **Man page tables with `T{` text blocks are read as tables.** Any tbl table holding a
  `T{` ... `T}` text block, as nearly every man-pages ATTRIBUTES table does, became a
  code block of raw roff. Text blocks are now read as cells, through a nested parse,
  so requests inside them (`.BR`, `.UR`/`.UE`, `.br`, even lists) work. Fields after
  `T}` continue the row, and `.T&` format changes are skipped. `syscalls(2)`, with 133
  text blocks, now converts to a Markdown table. In the other direction, the man
  renderer writes a cell that holds a link or a hard line break as a text block, so a
  link in a table survives a man round trip. A cell of just `_` or `=` is protected so
  tbl does not draw a rule, and table cells carry their column's alignment.
- **markdown: emphasis and strong delimiters are written so they close (#529).** Three
  shapes came back as literal stars:
  - **Whitespace at a span's edge.** `Strong("bold ")` then `"after"` was written
    `**bold **after`, and a `**` next to a space does not delimit. Whitespace at either
    edge of an emphasis, strong or strikethrough span now goes outside it:
    `**bold** after`.
  - **Neighbor spans sharing a style.** `Emphasis[Strong("Meta")]` then
    `Strong("-analysis")` was written `***Meta*****-analysis**`, and the five stars
    read as one run. Neighbor runs are now merged so each style opens once:
    `***Meta*-analysis**`. An emphasis nested in an emphasis is no longer written `**x**`,
    which read as strong.
  - **Crossing spans.** Where one span closes and another opens with no shared style
    (`**x *a***` then `*b*`), the second is written with `_` (`_b_`).

  A style change in the middle of a word, with no space, still cannot always be
  written: CommonMark reads `***a*b*c***` and `*q.*a` differently from what was meant.
- **markdown: a link or image whose URL holds a space, an unmatched parenthesis or a
  line break is written so it reads back.** The renderer wrote every URL bare, as
  `[text](url)`, so `file:///C:/My Docs/a.pdf` read back as plain text and
  `https://example.com/x)y` as a link cut short at the `)`. Such a URL is now written in
  the pointed form `[text](<url>)`, line breaks and control characters are
  percent-encoded, and a backslash that would escape the next character is doubled. The
  same applies to images and reference definitions. A title holding a `"` is escaped
  instead of ending the title early.
- **A Word, PowerPoint or Excel 97-2003 file is no longer reported as a broken
  Outlook message.** All four formats are OLE2 compound files with one shared
  signature, and the Outlook parser claimed that signature outright, so `all2md
  report.doc` failed with "Failed to parse MSG file: does not contain a properties
  stream". Detection now reads the names of the streams under the container's root
  (`WordDocument`, `PowerPoint Document`, `Workbook`, `__substg1.0_*`) with a small
  standard-library reader, `all2md.utils.cfb`, that seeks past the 1 KB detection
  sample to the directory. A message is still routed to the Outlook parser, a `.doc`
  to the new `doc` parser and a `.ppt` to the new `ppt` parser (both below). An Excel
  97-2003 workbook, which nothing reads yet, fails with a `FormatError` that names its
  format and suggests saving it as `.xlsx`. Only the root's own children count, so a
  message carrying an embedded Word file stays a message.
- **Outlook `.msg` files convert again; every real one used to fail.** The parser
  read `message_id` from extract-msg's message, an attribute that library has
  never had (it is `messageId`), so any message got as far as its headers and then
  stopped with "Failed to parse MSG file: AttributeError". The test suite stubbed
  extract-msg with the same wrong attribute, so it passed. Three further mismatches
  surfaced once real files were read:
  - `To`/`Cc` are now built from extract-msg's structured recipient list. Its
    joined strings use `;`, which the email package reads as the end of an address
    group, so every recipient after the first was dropped.
  - A display name that only repeats the address is omitted.
  - The HTML body arrives as bytes. It is now decoded and kept beside the plain body
    as an alternative, as in an `.eml`, so the EML options (`include_plain_parts`,
    `convert_html_to_markdown`) can choose it. A failure reading it is logged, not
    swallowed.

  The `outlook` extra now requires `extract-msg>=0.56.1`. With 0.37.1, the previous
  floor and the locked version, reading the HTML body of an RTF-encapsulated
  message (which is how Outlook usually stores HTML) crashes inside extract-msg
  under current RTFDE. The stub in the golden tests now mirrors extract-msg's real
  API, and a contract test checks the attributes the parser uses against the
  installed library.
- **pdf: a link is one link, not one per text span.** A PDF link annotation covers a
  rectangle, and every span inside it became a link of its own: "BioMed Central" came
  out as `[Bio](u)[Med](u)[ ](u)[Central](u)`, and a wrapped reference as one link per
  printed line. Neighboring links to the same URL and title, with only whitespace or
  line breaks between them, are now merged into one. On PMC2500011.1 that takes 43
  links to 18, with the same 16 URLs.
- **pdf: TeX math symbols embedded without a Unicode map are read.** TeX's math symbol
  (cmsy) and extension (cmex) fonts put glyphs at codes 0x00-0x1F, and a PDF that
  embeds them without a ToUnicode map gave those codes as they are: "Scoring ≥50%"
  arrived as "Scoring" followed by a control character, which the DOCX and EPUB
  renderers then dropped. Codes 0x00-0x1F in those fonts are now mapped through the
  published tables (≥, ≤, −, ∗, •, ±, ×, … and cmex's delimiters), in body text and,
  on a page with one such font, in table cells. Fonts re-encoded per document are left
  as they are.
- **pdf: a year at the start of a line is no longer read as a list number.** A
  reference whose year wrapped onto a line of its own ("... Wageningen Press;" then
  "2001.") became an ordered list starting at 2001, with one empty item, and the year
  left its reference. An ordered-list number now has at most three digits, so the year
  stays prose and joins the reference again.
- **reStructuredText: nested lists read back as nested lists** (#517). The renderer wrote a
  nested list on the line after its parent item, six columns in, and docutils read the
  parent's text and the list as a definition list, so the item lost both its paragraph and
  its list. A nested list now sits a blank line below the item's text at the item's text
  column (three columns for `1.`, four for `10.`). The other blocks of a list item keep the
  blank lines between them, so a code block or a second paragraph inside an item no longer
  fuses with the text above it either.
- **A single compressed file now converts as what it holds.** `ls.1.gz`, `data.csv.gz`,
  `notes.md.gz`, `page.html.bz2` and `x.json.xz` all failed or came out as garbage.
  The archive parser took every gzip, bzip2 and xz signature to be a compressed tar
  ("Invalid TAR archive"). Worse, detection trusted the MIME type of the name inside
  the compression, so `notes.md.gz` went to the Markdown parser, `report.txt.gz` to the
  DokuWiki parser and `x.json.xz` into a code block, each reading compressed bytes as
  text. Detection now ignores a MIME type that comes with a compression encoding, and
  the archive parser checks the first decompressed block: a tar is read as before,
  anything else is decompressed and detected as `ls.1`, `data.csv` and so on. With no
  outer name it uses the name stored in the gzip header. Decompression runs under the
  archive limits (1 GB, and a 100:1 ratio once past 10 MB). Concatenated members are
  joined as `gzip -d` does. A truncated, corrupt or doubly compressed file fails with a
  `MalformedFileError`.
- **Markdown piped to stdin is read as Markdown.** Detection by content had no test for
  Markdown, so `cat notes.md | rcat` (or `| all2md -`) read it as plain text and printed
  `\# Heading`. Nameless text that every content detector declined is now read as Markdown
  when it carries two kinds of Markdown mark (ATX headings set off by blank lines, lists,
  links, strong emphasis, tables, fenced code, block quotes, inline code) and nothing of
  another language's syntax (program statements, reST directives and roles, Org keywords,
  minified JavaScript); fenced code is set aside first, so a README full of shell examples
  still counts. Markdown that opens with YAML (`---`) or TOML (`+++`) front matter is
  recognized before the YAML detector, which used to claim it, and a Markdown note that is
  only a heading and a bullet list is no longer read as a YAML list. Over the repository's
  own files the test says yes to 84 of 104 `.md` files (the rest are short snippets with one
  kind of mark, which stay plain text) and to 2 of 1,390 other text files. Without the
  Markdown parser installed (mistune), nameless text stays plain text as before; a named
  file is unaffected.
- **Rich output's install hint named an extra that does not exist.** The CLI said
  `pip install all2md[rich]`, in the warning printed when rich is missing, the `--rich`
  option group's help and the `config generate` template; `rich` comes with `cli_extras`
  (and `all`), and the hints now say so. The docs had the same mistake.
- **The example Jinja templates render with the default options.** All four
  (`ansi-terminal`, `custom-outline`, `docbook`, `metadata.yaml`) read `metadata.title`,
  which `strict_undefined` (on by default) turns into an error for any document without a
  title. They now use `metadata.get(...)`, and a test renders each one.
- **Docs: reading documents in the terminal.** The README introduces `rcat` (`all2md FILE
  --rich`) as a terminal reader for every supported format, and `cli.rst` documents it,
  along with `-f` for `--force-rich`, `ALL2MD_PAGER`, the correct `ALL2MD_RICH_NO_WORD_WRAP`
  (it said `ALL2MD_RICH_WORD_WRAP`) and PowerShell's `$env:PAGER`. `--pager` is described as
  the explicit opt-in it is, not as automatic paging for long documents.

### Security

- **pyjwt 2.13.0 → 2.15.0, urllib3 2.7.0 → 2.8.0 and virtualenv 21.5.1 → 21.7.13 in the
  lock file** (#537, #552), closing 20 advisories between them, among them PyJWT's
  CVE-2026-102268 (asymmetric-PEM confusion-guard bypass) and urllib3's CVE-2026-97687
  (HTTPS proxy TLS configuration ignored). None of the three is a direct dependency:
  pyjwt arrives with the `mcp` extra through fastmcp, urllib3 with the `chunk` extra
  through tiktoken and requests, and virtualenv only with the pre-commit development
  tool. all2md calls none of the affected functions itself; a fresh install resolves
  their newest releases regardless, and the bump brings CI and development environments
  in line.

## [1.15.1] - 2026-09-18

### Security

- **soupsieve 2.8.4 → 2.9.2 in the lock file** (CVE-2026-85999, CVE-2026-86000, two
  polynomial-time ReDoS findings in its CSS selector compiler). all2md's only selector
  path is the HTML renderer's template injection, whose selectors come from the caller's
  options rather than from document content, so exposure was low; fresh installs already
  resolved past it and the bump brings CI and development environments in line.

### Fixed

- **xlsx, pdf, latex: three silent `except: pass` fallbacks now log at debug level** (the
  cell alignment reader, the PDF date parser, the LaTeX heading title fallback). Behaviour
  is unchanged; the swallowed error is recorded.
- **rst: two adjacent lists of the same kind stay two lists (#496).** A blank line does not
  end a reStructuredText list, so two bullet lists written back to back came back from
  docutils as one, and two enumerated lists came back as one whenever the second continued
  the first's numbering — the shape a restarted DOCX list or a pair of HTML `<ol>` elements
  arrives in — taking the second list's `start` with it. The renderer now switches marker for
  a list that directly follows one of its own kind (`-` after `*`, `3)` after `2.`, and back
  for a third), which is where docutils ends a list. The round-trip fuzzer gains the
  continuing-numbering shape as an invariant for every text format.
- **pdf: a numbered list whose markers are their own spans is a list again, when it is
  indented (#503).** Word prints a list item as three spans — number, tab, text — and the
  marker reader refused to cross that boundary for a number because a reference list arrives
  split the same way. Position separates them: over the 128-article PMC dev corpus every split
  number at the body margin was a reference or numbered heading, and every one 10pt or more
  past the surrounding prose was a list item. The walk now crosses for a number only when the
  paragraph sits 10–120pt past the last paragraph left as prose. Ordered lists also carry the
  number they were printed with into `List.start`, so a list that opens at "8." renders from 8
  rather than from 1 — which is also what makes a reference mistaken for a list item cost
  nothing in the text.
- **asciidoc: two adjacent lists of the same kind stay two lists (#497).** A blank line
  does not end an AsciiDoc list, so two bullet lists written back to back came back as one,
  and a restarted ordered list continued the numbering of the list before it — the shape a
  restarted DOCX list or a pair of HTML `<ol>` elements arrives in. The renderer now writes
  AsciiDoc's documented separator, the line comment `//-`, before a list that directly
  follows one of its own kind at the document and block-quote level; the parser ends the
  first list there and keeps the comment as a `Comment` node, as Markdown does with its
  `<!-- -->`. Two adjacent lists nested under one item still merge: a comment line there
  ends the outer list instead.

## [1.15.0] - 2026-09-16

### Added

- **benchmarks/comparison: the table gap to the strongest baseline is diagnosed, and it is
  entirely order — none of it is content.** `benchmarks/comparison/tablediag.py` scores every
  attainable truth table twice against the same output: the published n-gram measure, and an
  order-free multiset token containment. The audit that preceded it established why the pair
  is needed — the median table cell is two words and 69–83% of a truth table's 5-grams cross
  a cell boundary, so the published figure is overwhelmingly cell adjacency and reading
  order, and quoted alone it reads as content recovery, which it is not.

  On 146 attainable tables of the sealed holdout, **all2md holds 99.8% of every truth table's
  words** — the best of the three tools and effectively at ceiling — against an n-gram figure
  of 0.838. There is no content deficit left to close, and a tool can only be charged for
  losing order once it is shown to have the words.

  What separates the tools is how many rows each cuts a table into: all2md's row count
  matches the truth's 54% of the time against Docling's 81%. The per-table disagreement is
  also far more symmetric than the mean suggests — Docling wins 35 tables by more than ten
  points, all2md wins 29 — and **97% of Docling's wins are the same words in a different
  order**. The reading publishes pymupdf4llm's row column as its own guard: it gets more row
  counts right than all2md and still scores worst of the three, so row grouping is what
  separates these two tools on this corpus rather than a general ranking.

  Two negatives ship with it rather than being left as folklore. The win direction clusters
  by *article* (64.1% within-article agreement against a 31.6% permutation null, p = 0.004),
  but every document-level variable probed came back flat: ruling density, rules drawn as
  rectangles rather than line items, journal identity, two-column layout, landscape pages,
  and table shape. And the one mechanism that looked decisive priced out at nothing — half of
  all recorded grids arrive with no vertical gap between any two lines, because a ruled
  table's row boxes share edges, and merge recall there collapses from 79.5% to 29.2%. Those
  grids are already correctly rowed, which is *why* they tile, so the collapse is worth
  +0.017 to +0.032 of containment against +0.054 to +0.101 for grids with real geometry. A
  merge-recall number can look catastrophic and be worthless; a grouping lead has to be
  priced in containment before it is chased.

  The conclusion recorded with the reading is that the residue is a model-class difference —
  a learned table-structure model over the page image against geometry rules over extracted
  words — and not a rule all2md is missing. Table work stops there rather than continuing to
  fit heuristics to a corpus.
- **benchmarks/docx: a scripted DOCX ground-truth corpus, generated by driving Word.**
  DOCX is the next fidelity frontier and its defects are already named — tracked changes
  vanish silently, `HYPERLINK`/`REF`/`SEQ` fields are never read, style-inherited
  numbering is lost on exactly the corporate templates that use it — but until now the
  only instrument pointed at them was the round-trip score, which is self-referential: a
  parser and a renderer that agree on a wrong reading score perfectly.

  There is no bucket of DOCX files with independent structural truth beside them, the way
  PMC pairs a publisher's PDF with its JATS. So the truth is generated: a case script
  drives a live Word over COM through [`wordlive`](https://pypi.org/project/wordlive/),
  and because the script knows exactly what it put in the document it writes an
  expected-facts record beside it — while Word's own serializer produces the file, so the
  markup is what Word really writes rather than what a Python writer believes Word writes.
  That keeps truth and artifact coming from different tools, which is what makes the PMC
  lane trustworthy. It also buys something a collected corpus never can: paired
  minimal-difference documents, two files identical but for one construct.

  The lane opened with sixteen documents across eight families, six of them controls, and
  holds 23 cases at this release. Generation cannot run in CI, so it lives in
  `benchmarks/docx/generate/` and the corpus bytes are committed and digest-pinned for CI
  to replay. Every case verifies its own claims against the saved XML and is re-checked
  after a Word re-save; revision authorship is pinned so no machine identity leaks into a
  truth record. The scoring side landed afterwards, in the same order `benchmarks/pmc`
  landed in, and now gates every pull request (see *Changed*).

  Truth records carry no claim about how all2md parses anything. Two predictions written
  into the design from a code survey were both wrong in the same direction — a silent
  total loss where graceful degradation was assumed — so today's behaviour is measured
  rather than asserted.

  A measurement ships alongside. `numfmt-map.json` records what OOXML `w:numFmt` value
  each Word `WdListNumberStyle` constant actually writes, measured rather than read off
  the documentation because the constant names mislead (the one named `GBNum1` writes
  `decimalEnclosedFullstop`; `chineseCounting` comes from a different constant entirely).
  It sized a defect as a side effect: Word writes **46 distinct `w:numFmt` values and the
  DOCX parser recognised five**, so the other 41 left an ordered list undetected as
  ordered — and that unrecognised set is almost entirely CJK, Hebrew and Arabic numbering.
  That defect is fixed in this release (see *Fixed*).
- **benchmarks/pmc: the ground-truth oracle can now be audited by running something, rather
  than by noticing.** `python -m benchmarks.pmc.audit` carries five checks over a cached
  corpus — where blocks sit against the attainable bar, what the `MIN_NGRAMS` floor removes,
  what the published `title` row is actually made of, blocks repeating another block's text,
  and projected words the PDF's text layer never holds. None of them convert anything, so
  each runs in about a minute. They exist because the projection's element-boundary space
  (#470) went unexamined for months while every figure in the lane rested on it, and the
  penalty it produced was several times larger than the structural defect it hid.

  The first run found three things clear and one not. The 0.80 attainable bar is sharply
  bimodal on both development corpora and so is not a knife edge; duplicate truth blocks are
  0.19% and benign under set containment; and the 2.6% of projected words the text layer
  lacks (ORCID digits, institution identifiers, licence URLs) sit in blocks the ceiling
  already excludes. But the floor never scores **22.6% of ground-truth blocks, including 41%
  of titles** — and of the title blocks that are scored, 2,208 are reference-list entries
  against 148 section headings, because `Introduction` and `Discussion` are two words. The
  published `title` figure is largely a statement about reference lists. Tables are
  unaffected at 0% unscored.

- **benchmarks/comparison: section headings can be scored, and across every tool.** A truth
  heading counts as recovered only when the converter emitted a *heading* with the same text
  — structure rather than containment, which is what makes it immune to the floor problem
  above and to `Introduction` appearing in every article's prose. It needs no page
  attribution, so unlike reading order and table structure it scores third-party output as
  readily as our own. On the sealed holdout's 1,790 section headings, **every tool loses
  about a fifth of them into the prose stream**: all2md recovers 79.0% of printed headings,
  Docling 80.3%, pymupdf4llm 79.2%. Two controls are reported, because scoring an article
  against the wrong output still matches 15.6% on a shared vocabulary of
  `Introduction`/`Discussion`/`Funding`; restricted to headings appearing in fewer than five
  articles the control is 1.4% and all2md reads 79.0%.

### Changed

- **benchmarks/comparison: the sealed holdout is re-read, and the table gap to Docling is 6.2
  points rather than the 16.7 published.** Two corrections landed between the readings. The
  ground truth stopped printing a space the page does not print, and all2md's outputs were
  regenerated at `2925f5c`, which carries the row-grouping fixes the previous reading's
  outputs predate. Of the 10.5 points closed, **7.1 are the truth correction and 4.1 are the
  parser**. The baselines were deliberately not re-run — their markdown is byte-identical to
  the previous reading, re-scored — so the movement is attributable to the two things that
  changed. `results-2026-08-29.json` records it; the superseded figures in the 2026-08-28
  section are labeled rather than edited.

- **The obvious reading of that correction is wrong, and the artifact says so.** It is not
  that the broken truth flattered Docling: on the 132 tables attainable under *both* truths,
  no tool's recovery changed at all — all2md 92, Docling 114, pymupdf4llm 83, before and
  after. The whole movement is **13 tables that became attainable**, of which all2md recovers
  8, pymupdf4llm 5 and Docling 1. They are the tables dense in glued inline markup — `X1`,
  `RRHF`, `0.552a`, `NSCLCb`, `Willis43` — which the old truth spelled with spaces, putting
  them outside the ceiling for every tool. Inside a table cell Docling prints `X 1 (W)` where
  all2md prints `X1 (W)`; both get it right in prose, so it is Docling's table pipeline rather
  than its text extraction. all2md also now leads recall of attainable outright at 97.3%, and
  novel share is unmoved at 0.55% — it has survived a corpus reseal *and* a ground-truth
  correction without shifting.
- **benchmarks/comparison: the heading measure's reading is published, and the lane's scope
  sentence stops excluding it.** The README claimed heading fidelity "requires all2md's page
  attribution and cannot score other tools", which stopped being true when
  `benchmarks/comparison/headings.py` landed — it matches a truth heading only against a
  heading the tool emitted, which needs no page attribution and so scores third-party output
  as readily as our own. Reading order and table *structure* are still all2md-only, and the
  sentence now says only that.

  Its first reading was recorded in a commit message and nowhere a reader would look, so it
  now sits with the lane's other readings: on the sealed holdout's 1,790 section headings,
  **all2md 79.0%, Docling 80.3%, pymupdf4llm 79.2%** of the headings the page actually
  printed. **Every tool loses about a fifth of them into the prose stream** and the three sit
  within about a point of each other — a blind spot of the field rather than a place all2md
  trails. Two controls are quoted with it, because the shared vocabulary of
  `Introduction`/`Discussion`/`Funding` holds the whole-corpus control at 15.6%; on headings
  appearing in fewer than five articles it falls to 1.4%.
- **The DOCX benchmark lane now gates every pull request.** Its corpus is Word-generated
  documents committed as bytes — 23 cases at this release — so replaying it costs seconds
  and depends on nothing external — but the gate had been living only on a
  developer's machine while six parser fixes landed against it. It now runs in the test
  suite: nothing crashes, no control case reports a defect, and scoring cannot silently
  produce no findings. The defect *count* is deliberately not gated, since a gate on it
  would punish adding a corpus case that exposes a real defect.
- **benchmarks/pmc: the born-digital lane is re-recorded against the corrected ground
  truth.** `reference.json` now holds the CI reading taken on `main` at `2925f5c`, the
  first since the JATS projection stopped printing a space the page does not print. Almost
  all of the movement is that correction rather than a parser change, and the published
  page says so: raw recall 62.3% → **63.8%**, table attainable-recall 82.7% → **84.9%**,
  `table_content_similarity` 0.611 → **0.629**, `table_structure_similarity` 0.622 →
  **0.636**, `text_content_similarity` 0.683 → **0.690**, caption recall 94.4% →
  **97.7%**, supported share 95.5% → **95.6%**. **Recall of what is attainable is
  unchanged at 98.9%** — the correction puts more of the ground truth inside the ceiling
  and recovers it in the same proportion, which is what a published ceiling is for. Ground
  truth coverage of the page falls 0.965 → **0.932** for the same reason, and its maximum
  falls 1.197 → **1.122**: the projection was claiming more words than the page shows,
  which is precisely the direction a spurious space produces.

- **docs: one published table-surplus figure was stale, and the figures gate could not see
  it.** The census reports the surplus split by source; the page prints both halves, but
  only the first is a snippet the gate renders from the artifact. `outside_jats` fell from
  42 to 40 at the previous re-record and the derived "the other 22" was never updated. It
  now reads **20**. The gate covers declared snippets, not the prose around them, which is
  the second time that gap has produced a stale published number.
- **benchmarks/pmc: the held-out corpus was redrawn, and the rule that keeps it held out
  is now a test.** The 110-article corpus drawn at `--seed-offset 250000` had stopped being
  held out: an audit found its article ids in six tracked files, five of them source or
  tests, each one a threshold or strategy chosen against held-out data — the column-crossing
  tolerance, the footer height-share band, the gridded-prose dominance bar, a table
  transcribed verbatim as a fixture, and a comment in `_pdf_tables.py` citing one of its
  articles as "the worst table on the corpus". That is wider than the column axis previously
  believed to be affected; the table figures were in-sample too. It is retained as a second
  development corpus (`manifest-tuned.json`) rather than deleted, because those exemplars
  are real and the tests citing them are good tests. A fresh **103-article** holdout is
  drawn at `--seed-offset 125000`, verified disjoint from both development corpora, and
  materializes under its own cache root so reaching for it takes a deliberate act rather
  than a default path. `tests/unit/test_pmc_holdout_seal.py` fails if any tracked file names
  a held-out article — run against the retired corpus, it catches all six historical leaks.
  The fresh corpus is deliberately **not scored yet**: every comparison figure published
  before 2026-08-27 is an in-sample reading and is now labeled as one.

- **benchmarks/pmc: the born-digital filter's second arm is not only a backstop, and the
  corpora under-represent short graphics-free articles.** Twenty of the new draw's 22
  era-seeds returned a full five articles; two returned none and three, both exhausting
  their candidate budget on `no_vector_drawings` — an arm that had fired exactly zero times
  across both earlier builds. The regions were probed rather than assumed. One deposits
  rasterized pages that still carry a text layer and JATS paragraphs, where the arm is doing
  its documented job; the other deposits short born-digital pieces with a real text layer
  and no graphics at all, which the filter rejects even though they are born-digital by
  every meaning the corpus intends. The filter is left unchanged, because changing it
  between corpora would cost the comparability that makes the three sets worth having, and
  the quota was not forced by walking further into a barren run — that would draw five
  articles from the one publisher's template that made it barren. 103 articles across 20
  eras is the honest draw.

- **benchmarks/comparison: first reading of the sealed holdout, and the table gap is three
  times wider than the tuned corpus showed.** 103 of 103 articles converted by all three
  tools with zero conversion or parse failures. all2md keeps the invented-text lead that
  the lane exists to measure — **0.55% novel share** against Docling's 2.05% and
  pymupdf4llm's 6.26%, barely moved from the in-sample 0.62%, which is what an honest
  number does when the corpus changes underneath it — and leads raw precision at 93.9%.
  Recall is a three-way tie inside 0.65 points. The cost of the seal: **table-text survival
  reads 69.7% against Docling's 86.4%, a 16.7-point gap where the burned corpus showed
  4.8.** Both tools moved, so this is not a regression; it is the old gap having been
  measured against data the table work was developed on. Two claims are retired with it:
  all2md is no longer the worst table over-emitter (226/164, against pymupdf4llm's 276 and
  Docling's 206), and the reading's speed column is not comparable across readings — every
  tool measured 1.8-2.5x slower than its own record in the session, while a v1.13.0
  worktree measured within 2% of HEAD, so it is ambient machine state and should be read as
  an ordering only.

### Fixed

- **DOCX: comments keep their words together, and a thread keeps its shape.** A comment's
  text was joined with a space at every run boundary (`Recon sider  this`) and its
  paragraph breaks were lost. Each comment now records the text it is anchored to, the
  comment it replies to, and whether its thread is resolved (`anchored_text`,
  `parent_label` and `resolved` metadata), and the Markdown renderer prints them in the
  comment header, e.g. `Reply comment2 to comment1 by Bob` and `[resolved] on "the text"`.
- **DOCX: content controls no longer swallow the content they wrap.** A content control
  (`w:sdt`) is how Word marks a fill-in region — an author name on a title page, a date
  picker, a rich-text block in a corporate template — and it is also what Word writes
  around a table of contents or a bibliography. The control is a wrapper: the real content
  sits one level down inside `w:sdtContent`, and every reader in `python-docx` looks only
  at direct children, so that one extra level made content disappear in five separate
  places at once. Measured, each one a total and silent loss: a controlled paragraph never
  reached the output; an inline control's text dropped out of the middle of its sentence;
  a controlled table vanished whole; a controlled table row vanished; and a controlled
  paragraph inside a cell left the cell reading empty.

  Rather than teach five readers about `w:sdtContent` and leave a sixth for a user to
  find, the wrapper is now removed on the element tree before anything reads the document
  — the same treatment tracked changes already get, and for the same reason. Nesting
  needs no special case, and a document that carries no controls is not touched or copied
  at all.

  Placeholder text is kept. An unfilled control holds Word's own boilerplate ("Click or
  tap here to enter text."), and while it is tempting to drop it, that text is what the
  page prints and a template's empty fields are much of what makes the template worth
  reading. Suppressing them would trade one silent loss for another.
- **DOCX: display equations are no longer dropped, and radicals no longer lose their
  contents.** Two defects, both found by the new `benchmarks/docx` lane on its first run,
  and both silent.

  Word writes a standalone display equation as a bare `m:oMath` element sitting directly
  under `w:p` — it only uses the `m:oMathPara` wrapper when an equation shares its
  paragraph with other content. The block extraction path accepted only `m:oMathPara`,
  and the inline path searched inside runs, which never sees it: `python-docx` yields
  only `w:r` and `w:hyperlink` children, so an `m:oMath` is invisible to `Paragraph.runs`
  and `Paragraph.text` alike. The equation fell between the two paths and was **dropped
  entirely** — not degraded, not misplaced, simply gone, with the surrounding paragraphs
  converting perfectly. Paragraph content is now walked in document order, so a bare
  `m:oMath` alone in its paragraph becomes a `MathBlock` (Word displays it as one and
  gives it the centred `Equation` style) while one sharing a paragraph with text becomes
  a `MathInline` **in its original position**, between the words it sits between rather
  than appended after them.

  The second was worse for being invisible. `_omml_handle_radical` looked for a child
  element named `m:base`, which is not in the OMML schema — the radicand is `m:e`, like
  every other OMML container. So every radical resolved to the empty string and vanished,
  taking its contents with it while the surrounding expression carried on looking
  entirely plausible: the quadratic formula converted to `\frac{-b±}{2a}`, which is
  well-formed LaTeX, renders without error, and is wrong. It is now
  `\frac{-b±\sqrt{b^{2}-4ac}}{2a}`.

  There were no OMML tests at all, which is how a handler naming a non-existent element
  survived; `tests/unit/test_docx_omml.py` now covers the conversion directly. The
  corpus check was tightened at the same time — it asked only whether anything
  math-like survived, which a radical that had silently emptied itself would have
  passed.
- **DOCX: `HYPERLINK` fields become links, and `SEQ` captions keep their number.** A Word
  *field* stores an instruction beside the result Word last computed, and the result is
  what the page prints — so nothing here evaluates anything, it reads the half Word
  displays and drops the half it does not. Two encodings, both of which hid something:

  - `w:fldSimple` keeps its result in **child runs**, and `Paragraph.runs` yields only
    direct children, so the result was a grandchild and invisible. A caption printed
    `Figure :` with the number missing.
  - `w:fldChar` marks the instruction with `begin`/`separate`/`end` runs. Those results
    were visible, but the instruction's meaning was not, so a `HYPERLINK` field printed
    its target as bare prose where the `w:hyperlink` element would have produced a link.

  Fields are resolved on the element tree before any reader sees the document, the same
  treatment tracked changes and content controls get. A field is **not paragraph-scoped**
  — Word routinely opens one in one paragraph and closes it in the next — so the walk goes
  through the whole tree in document order, and it keeps a stack because fields nest: a
  result computed inside another field's *instruction* is dropped with it rather than
  leaking into the text. A field Word never computed shows nothing, which is what the page
  shows.

  `HYPERLINK \l "bookmark"` is deliberately left as plain text: it targets a place inside
  the document rather than a URL, and guessing an anchor syntax for it would be worse.
- **DOCX: lists keep the numbers Word prints.** A list interrupted by a paragraph carries
  on counting instead of starting again at 1, a level's start value (`w:start`) is
  honoured, and Word's "Restart Numbering" splits two lists written back to back instead
  of fusing them into one. The count runs through numbered headings and table cells in
  document order, and a list whose first items sit deeper than the items after it no
  longer loses them.
- **DOCX: a merged table cell is written once, not once per column or row it covers.**
  `python-docx`'s `Row.cells` returns one cell per grid position and repeats a merged
  cell at every position it spans, so a cell merged across two columns printed its text
  twice, and a cell merged down two rows printed it again in the row below. The parser now
  walks the row's real `w:tc` elements: `w:gridSpan` becomes the cell's colspan, and a
  `w:vMerge` continuation extends the cell that restarted the merge instead of becoming a
  cell of its own. Word shows only that cell's content, and so does the output. The
  flattened (`preserve_tables=False`) path reads the same cells, so it no longer repeats
  merged text as extra paragraphs.

  A row that starts past the first grid columns (`w:gridBefore`, common in tables
  converted from older formats) now gets an empty cell for the skipped columns, so its
  cells stay in their own columns instead of sliding left.
- **DOCX: footnotes and endnotes keep their formatting, tabs, links and lists.** Every
  note paragraph was read as plain text, so `**bold**` in a note printed as `bold`, and
  the space Word puts after the note number printed as a double space (`[^1]:  text`).
  Tracked changes, content controls and fields inside notes are now resolved too: before,
  `revisions="reject"` still printed text inserted in a note, and `revisions="mark"` did
  not mark it.
- **DOCX: a numbered list that runs from one footnote into the next keeps counting.** It
  restarted at `1.` in the second note where Word prints `3.`, `4.`. Footnotes and
  endnotes count their lists separately from the document body, as Word does.
- **DOCX: a list numbered by a Word *list style* is no longer demoted to bullets.** Word
  writes a numbering style as a **pair** of `w:abstractNum` elements: one holds the nine
  levels and carries `w:styleLink` naming the style, and a second holds *no levels at all*
  and carries `w:numStyleLink` pointing back at the same style. The paragraphs' `w:numId`
  points at the empty one, so reading the levels off it found nothing, the format could not
  be named, and the fallback text sniff defaulted to bullet — the list survived, the item
  text survived, and the numbering quietly did not.

  The two are now paired by the style they name. ECMA-376 routes the indirection through
  `styles.xml` — `w:numStyleLink` names a style whose own `w:numPr` names the real
  `w:numId` — and that lands on the abstract declaring `w:styleLink` for the same style,
  so the pairing needs no second part to be read.

  This is the shape Word writes whenever numbering is applied from a list style rather
  than typed onto the paragraphs, which is what a template gallery does, and the corpus
  now carries a Word-generated case for it.
- **DOCX: numbering prints the labels Word shows.** A numbered heading reads
  `## 1.1 Definitions` or `# Article I Definitions` instead of losing its number. A clause
  labelled `(a)`, `1.1` or `03)`, which Markdown list syntax cannot write, becomes a
  paragraph starting with that label, while plain `1.` lists stay Markdown lists. Letter,
  Roman, zero-padded and legal (`w:isLgl`) numbering are all written as Word prints them.
  A list followed directly by a heading is no longer emitted after the heading. The
  Markdown renderer now escapes a paragraph that begins like an ordered list marker
  (`03)`), so it no longer reparses as a list.
- **DOCX: ordered lists numbered in Chinese, Japanese, Korean, Hebrew or Arabic script are
  no longer silently turned into bullets.** The parser recognised five `w:numFmt` values —
  `decimal`, `lowerLetter`, `upperLetter`, `lowerRoman`, `upperRoman` — out of the 46 Word
  actually writes. Everything else fell through to a text sniff that defaults to bullet, so
  the list survived, the item text survived, and the *numbering* quietly did not. The set
  being dropped was not a random tail: it is almost entirely CJK, Hebrew and Arabic
  counting schemes, plus everyday Western ones like `decimalZero` and the enclosed and
  full-width digits.

  The test is now for the exceptions rather than for a list of knowns. ECMA-376
  ST_NumberFormat enumerates some sixty schemes and only `bullet` and `none` are not a
  counter of some kind, so everything else is ordered — including `custom`, whose glyph
  lives in `w:numFmtCustom`, and including any value a future Word invents. Guessing
  "ordered" is the safe direction for an unknown value: it is far more likely to be one of
  the fifty-odd counting schemes than one of the two that are not.

  Measured on a sweep of every scheme Word writes, applied to a real Word-generated list:
  5 of 50 rendered as an ordered list before, 48 of 50 after, with `bullet` and `none`
  correctly the two that do not.
- **DOCX: bold, italic and strikethrough carried by a character style are emitted.** A run
  whose only character property is `w:rStyle` renders bold in Word when the style it names
  is defined bold, but `python-docx` answers `run.bold` from the run's own `w:rPr` alone,
  so it reported "no opinion" and the word printed as plain text. Legal and corporate
  templates put defined-term and party-name emphasis in exactly that place.

  The weight is now resolved through the cascade Word itself walks: `w:docDefaults`, the
  paragraph style chain, the character style chain, then direct run formatting. Bold,
  italic and strike are ECMA-376 17.7.3 **toggles**, so they do not resolve by override —
  the base is flipped once per *style level* that differs from it, which means a bold
  paragraph style and a bold character style cancel, while a child style restating its
  parent's `<w:b/>` does not (a `w:basedOn` chain is one level, flattened by override).
  Direct formatting stays absolute. These are Word's measured rules rather than a reading
  of the spec, borrowed from `docx-plus`, and all2md keeps its own small resolver rather
  than taking a dependency for them.

  **Inherited weight is judged relatively, which is what keeps headings intact.** `**`
  marks a span as heavier than the text around it, so a run that merely matches its
  paragraph has nothing to be marked against. `Heading 1` carries its own `<w:b/>`;
  marking every effectively-bold run would have wrapped every heading's text in `**`
  inside the `#`. Weight a run *inherits* is therefore compared against its paragraph's
  baseline — the same cascade without the character style or the run's direct formatting
  — and marked only where it rises above it. Weight a run states **directly** is marked
  as stated, whatever surrounds it: that is an explicit authorial act and is what all2md
  always emitted, so a directly bold run inside a bold heading keeps its `**`.

  One visible consequence beyond the defect: a run wearing a style that Word's own
  template defines with weight — `Intense Emphasis` is bold *and* italic — now arrives
  emphasised rather than as plain text. Two parser tests asserted the old, wrong shape
  and have been updated to the rendered one.

  Two layers are deliberately still unread: a **table style**'s weight, which needs the
  cell's position and its table's `w:tblLook` to reach, and the paragraph *mark*'s
  `w:rPr`, which formats the pilcrow rather than the paragraph's text. A `w:basedOn` cycle
  or an over-deep chain stops the walk and keeps what it resolved instead of raising.
- **DOCX: numbered and bulleted lists whose numbering lives on a paragraph style are
  detected again.** Word puts `w:numPr` on a paragraph or on that paragraph's *style*,
  and the parser read only the first. Corporate templates use the second almost
  exclusively — the paragraphs carry nothing but a `w:pStyle`, and the numbering is
  reachable only through `styles.xml` — so on exactly those documents an ordered list
  came out as a run of plain paragraphs, with the list structure and the numbers both
  gone. The style chain is now followed through `w:basedOn`, and `ilvl` and `numId` are
  each taken from the nearest place that sets them, which is how Word itself merges
  paragraph properties.

  Two things this newly-reachable markup made necessary. Numbering is switched on by
  `numId`, so a `w:numPr` carrying only an `ilvl` is not a list — Word's own built-in
  Subtitle style carries one, and treating it as numbering would have turned every
  subtitle into a list item; `numId="0"`, Word's explicit "no numbering", is likewise
  respected. And a level that comes from a style is shared by every paragraph using that
  style, so it cannot express nesting on its own: where `ilvl` is inherited rather than
  set on the paragraph, indentation still nests the item, which is how writers that
  cannot vary `ilvl` — `python-docx` among them, and the built-in `List Number` and
  `List Bullet` styles it leans on — have always expressed depth. An `ilvl` set on the
  paragraph is authoritative, and indentation beside it is only formatting.

  Two smaller repairs came with it. `numPr` is now read from the paragraph's own
  properties rather than from anywhere beneath it, so a numbering record inside a
  `w:pPrChange` no longer makes a paragraph a list on the strength of what it used to
  be. And the numbering definitions are parsed once per document instead of once per
  list item — the style-inherited case sends far more paragraphs through that lookup.
- **DOCX: a numbered list inside a table cell keeps its numbers.** A contract schedule or
  an obligations table often puts "The Supplier shall:" and its numbered clauses in one
  cell. Every paragraph of a cell was appended to the next with nothing between them, so
  the cell read as one run-on string — `The Supplier shall:deliver the goodsinvoice
  monthly` — with the numbering gone. A cell's paragraphs are now separate lines (`<br>` in
  a Markdown table), and a numbered or bulleted paragraph keeps a `1.` or `•` marker, counted
  per level within the cell. With `preserve_tables` off, the same paragraphs now form a
  real list that ends with its cell.

  A list that runs straight up to a table is also written before the table again; it was
  only closed by the next paragraph after the table, so it landed below it.
- **DOCX: a document left with Track Changes on no longer loses its insertions.** Every
  tracked insertion was dropped silently, which is neither accepting the revisions nor
  rejecting them — it is a third behaviour that loses text present in the document under
  *every* review state. A paragraph made entirely of one insertion vanished without
  trace; a substituted word left a double space behind, so `The quick crimson fox jumps.`
  converted to `The quick  fox jumps.` There was no warning and the output looked
  plausible, which is the worst combination: the ordinary state of anything under review
  in a legal, academic or business workflow converted to quiet nonsense.

  The cause was an unexamined library boundary rather than a decision anyone made.
  `python-docx` yields only `w:r` and `w:hyperlink` elements that are *direct children*
  of `w:p`, so a run inside `w:ins` is a grandchild and invisible, and a paragraph whose
  whole content sits in one `w:ins` reports zero runs and empty text; deletions vanish
  separately because their text lives in `w:delText`, not `w:t`. Anything built on
  `Paragraph.runs` or `Paragraph.text` inherited that silently.

  Revision markup is now resolved away on the element tree *before* anything reads the
  document, so every reader below — paragraph text, run iteration, list and heading
  detection, image discovery, table cells — sees an ordinary document and needs to know
  nothing about revisions. Resolving at the tree rather than at each reader is
  deliberate: patching readers one at a time would have left the next one to be found by
  a user. Resolution is a policy, so it is an option, `DocxOptions.revisions` /
  `--docx-revisions`:

  - **`accept`** (the default) — insertions in, deletions out: the document as approved,
    and what Word shows a reader by default.
  - **`reject`** — insertions out, deletions in: the original text before review.
  - **`mark`** — both kept, with deletions rendered as `Strikethrough` and every revised
    node carrying a `revision` entry in its `metadata` (type, author, date, id). This
    reuses the existing AST rather than adding a revision node type that every renderer
    would have to learn; the cost, accepted knowingly, is that strikethrough is a GFM
    extension and so `mark` renders fully only in flavours that have it.

  Move revisions (`w:moveTo`/`w:moveFrom`) are treated as the insertion and deletion
  halves they are. Revision marks on the *paragraph mark* are resolved too, and merge the
  paragraphs they join: deleting a pilcrow joins two paragraphs, and resolving that away
  without merging would leave a paragraph break that exists in neither the accepted nor
  the rejected document. Deleted and inserted table **rows** are dropped by the policy
  that resolves them away, rather than leaving a phantom empty row; and `reject` restores
  the previous properties a `w:rPrChange`/`w:pPrChange` records, so a paragraph restyled
  to a heading under review stops being a heading when the review is rejected. A
  `Document` handed to the parser by a caller is copied before any of this, never edited
  underneath them, and a document with no revision markup at all — nearly every document —
  is not touched or copied. Revisions inside footnotes and endnotes are covered by the note
  fix below.
  ([#480](https://github.com/thomas-villani/all2md/issues/480))
- **benchmarks/comparison: the heading measure no longer scores a printed section number as
  a miss.** JATS keeps a section number in a `<label>` sibling of `<title>`, and the
  projection reads only the title, so the ground truth said `Discussion` where the page said
  `4 Discussion` — and every converter that printed what the page prints was charged with
  losing the heading. `headings.py` now strips a leading run of number tokens from both the
  truth and the emitted heading, which is symmetric: a heading that genuinely opens with a
  number loses it on both sides and still matches.

  It was not a rounding correction. On the development corpus numbered headings are 8.4% of
  all section headings, and of the 99 all2md was charged with losing, **97 had been emitted
  correctly, number and all** — a recovery rate of 2.0% that is really 97.0%. Both baselines
  emit numbered headings at a similar rate (13.1% and 13.5% of their emitted headings), so
  the sealed-holdout reading moves for all three and the ordering does not change: printed
  headings recovered goes **all2md 76.4% -> 79.0%, Docling 77.4% -> 80.3%, pymupdf4llm 76.6%
  -> 79.2%**. The whole-corpus control rises with it, 13.7% -> 15.6%, since stripping numbers
  makes the shared heading vocabulary collide slightly more; the rare-heading control is
  unmoved at 1.4%. The finding that every tool loses a fifth of section headings into the
  prose stream stands, one fifth smaller than first published.
- **Markdown: two lists written back to back stay two lists.** A blank line does not end a
  Markdown list, so two ordered lists rendered one after the other read back as a single
  list -- the second list's own numbering merged into the first, and a list restarted at 1
  simply continued. The renderer now marks the boundary: in CommonMark, GFM and
  MarkdownPlus output the second list switches marker (`1)` after `1.`, `-` after `*`), and
  a third switches back; in the other flavors, which do not start a new list on a changed
  marker, an empty `<!-- -->` sits between them. The same holds inside block quotes and
  inside a list item holding two sublists.

  Two new round-trip invariants cover the shape in every text format. They also measured
  the same merge in the RST renderer (two bullet lists) and the AsciiDoc renderer (two
  ordered and two bullet lists), now recorded as known gaps.
- **Markdown: a paragraph beginning with `- ` or `+ ` no longer reparses as a list.** The
  renderer already escaped the other list openers — `*` everywhere it appears, and an
  ordered marker such as `03)` or `1.` since #499 — but the two remaining bullet
  characters were left bare, so a paragraph reading "- 5 degrees below" or "+ tax
  included" came back from its own output as a one-item bullet list. Any source can
  produce such a paragraph: DOCX, PDF, HTML and hand-written prose alike.

  A marker is escaped only at a paragraph's start and only when a space or the end of the
  text follows it, which is what leaves `-5`, `+44` and a mid-sentence dash untouched. A
  thematic break is a different node and still renders as `---`.
  ([#502](https://github.com/thomas-villani/all2md/issues/502))
- **A PDF table that centres its cells vertically no longer has its row grouping thrown
  away.** A guard refuses a grouping when one of a group's columns is filled in three or
  more separate runs, reasoning that a cell fills contiguous lines so a column inside one
  logical row is a single run. The reasoning holds for the cell but not for the grid of
  printed lines it is read out of: where the cells of one logical row are set at different
  heights, the extractor emits a line per distinct baseline, so a wrapped cell's lines
  alternate with its taller neighbours' and that one cell shows up as several runs. A
  gene/locus table printing "SH2B3" and "[64]" on either side of a line holding only the
  middle columns was condemned on exactly that count, and kept 0.15 of its text where its
  own printed lines allow all of it. A run is now counted only where the line starting it
  fills most of the grid's columns, which is what separates a row from a fragment; the
  bar sits at four fifths because a real row does leave a column empty where a value
  repeats, and the table this guard exists to protect elides a name on every row after
  the first of a group.

  This came out of an audit for heuristics fitted to the corpus they were developed
  against, and it is the clearest case the audit found. The guard predates the corpus
  drawn afterwards and fires on both -- 30 groupings across 10 articles -- but on the
  corpus it was measured against it never changes an outcome, while on the corpus drawn
  afterwards it costs 0.0289 mean n-gram containment against JATS ground truth across
  eight tables, three of which the fix takes to the best score their printed lines
  permit. Measured over the 225 truth tables of both development corpora the change moves
  n-gram containment 0.778 to 0.807 on the newer corpus with eight tables better and none
  worse, leaves the older one byte-identical, and takes tables recovered whole from 53 to
  54. Every fill share from 0.7 to 1.0 scores identically, so the bar is a plateau rather
  than a fitted peak. The sealed holdout was not consulted.
- **A PDF table whose row labels wrap no longer leaves every printed line standing as a
  row.** `merge_continuation_lines` decided continuations from a single anchor column, which
  cannot work when the column naming the rows is itself the one that wraps: a case-report
  table whose reference column prints "Suleiman", "et al.", "[8]" down three lines has that
  column filled on all of them, so no line reads as a continuation and each wrap becomes its
  own row. Row-major reading then interleaves the columns, and the table's words survive in
  the wrong order. The columns that genuinely mark rows are now found by *agreement* --
  several of them hold one short value per row and are filled on nearly the same lines --
  and a column filled on more than half a wrapping table's printed lines is refused, because
  a sparse data column mistaken for a row label is how a province column fused nine yak
  breeds into one column-major row. Four columns must agree before the pattern is believed;
  two coinciding is chance in a narrow table. They need only agree *nearly*: a multi-line
  header perturbs each marker by whichever of its lines that column's label sits on, so
  under exact equality the case-report table this was built from counted four distinct sets
  and merged nothing.

- **A table header that wraps is folded into one row.** A header cell sets at whatever
  height its own column needs, so a wrapping header's printed lines fill *disjoint* columns
  while a data row refills the columns above it; chaining while that holds ends exactly where
  the body begins. Disjointness alone is not sufficient and the difference matters: a
  two-tier header whose top tier spans column pairs leaves precisely the columns its
  sub-header fills, and folding that interleaves both tiers (measured 0.87 -> 0.79). The two
  are separated by what wrapping must leave behind -- a continued cell fills its column
  twice, a tiered header fills each of its columns once -- so the tiered header still keeps
  its rows.

- **A blank printed line inside a grid separates rows.** It was being absorbed as a
  continuation, letting a row start fold into the row above it across a gap the page had
  drawn precisely to keep them apart. It is now a boundary, and still emits no row of its own.

  Measured against JATS ground truth on both development corpora, over the 225 truth tables
  that reach a grid: n-gram containment 0.788 -> 0.808, twenty tables better and two worse,
  and 99 tables recovered whole against 89 before. Held separately the gain is 0.823 ->
  0.846 on the 66-article dev corpus with nothing worse, and 0.760 -> 0.778 on the
  110-article tuned corpus. The reachable headroom from row grouping alone is +0.059 and
  +0.098 on the two corpora, so this takes about a quarter of it; the rest of the table loss
  is column structure and words the extractor never reaches, which no row-grouping rule can
  address. The sealed holdout was not consulted.
- **A wrapped table cell no longer leaves its second line standing as a row of its own.**
  Deciding which printed lines form one logical row is what a PDF table parser gets wrong
  when it gets a table wrong, and the five rules that decide it are precise but
  incomplete: measured against the best grouping any rule could reach, they make about
  nine in ten of their merges correctly and find only two thirds of the merges available.
  The rest leave a wrapped cell as an extra row, which interleaves the table column-wise
  and scrambles far more than the wrap itself. A sixth signal now runs as a post-pass: a
  line sitting within 0.28 of the table's median line height below the one above, not
  beginning with a capital, and filling at most 0.55 of the columns is a continuation.
  All three are required -- tight leading alone folds the dense rows of a table with no
  row padding, lower case alone folds a genuine row whose first cell is a unit or a gene
  name, and partial fill alone folds every half-empty row, which is a mistake this parser
  has made before. Because it is a post-pass it can only join lines the rules above left
  separate, and never overrides a merge one of them made.

  Both constants are taken from the middle of a joint plateau rather than an argmax. The
  fill share scores identically from 0.50 to 0.65 on both development corpora and 0.75
  splits them; the gap share is flat from 0.17 to 0.45 on the older corpus, plateaus
  between 0.22 and 0.35 on the newer one, and falls off a cliff at 0.45. The gap is read
  against the table's own line height and never in points: a variant fitted to absolute
  gaps scored 93% on the corpus it came from and below the majority baseline on a corpus
  held out from it. Measured against JATS ground truth, mean n-gram containment moves
  0.8689 to 0.8729 on the older corpus with two tables better and none worse, and 0.8439
  to 0.8473 on the newer one with eight better and three worse. The sealed holdout was
  not consulted.
- **The PMC born-digital ground truth no longer prints a space where the page prints
  none.** The JATS projection joined every element's text with a space so that
  `<label>Table 2</label>` could not fuse onto the caption after it. Structural
  boundaries do need that space; inline ones do not, and JATS marks up part of a word
  constantly -- `bla<sub>CTX-M</sub>` is printed `blaCTX-M`, `T<sub>a</sub>` is `Ta`,
  `et al.<sup>12</sup>` is `et al.12`, `VAS 1<sup>st</sup> week` is `VAS 1st week`.
  Every such boundary put five n-grams of ground truth beyond the reach of any
  converter, all2md included, and the tables carry the most of them. The projection now
  renders an element as the page prints it: the source's own whitespace inside a line,
  a space only at a structural boundary. The set of inline elements is measured, not
  assumed -- across both development corpora these are the tags whose text abuts a
  neighbour with no whitespace in the source, `xref` 22,934 times down to the tens --
  and anything unrecognised keeps its space, because a missing space fuses two words
  into a token nothing can match while a spurious one only splits them.

  Measured on the recorded table replay over the two development corpora, correcting
  the truth alone moves mean n-gram containment from 0.814 to 0.843 (66-article dev)
  and 0.804 to 0.839 (110-article tuned), with 38 of the 41 tables that move getting
  better; several tables that scored 0.1 to 0.7 were in fact reproduced whole. For
  comparison, an oracle that cuts every recorded grid's columns at the best position --
  a perfect fix for tables the detector fuses side by side -- is worth 0.004 and 0.013
  on the same corpora, so the artifact was larger than the defect it was hiding. About
  3% of the ground truth's prose 5-grams are affected too. `benchmarks/pmc/reference.json`
  and every published figure drawn from it are re-recorded against the corrected
  projection in the same release.
- **benchmarks/pmc: the ground truth no longer discards half of a table the publisher split
  for the page.** A wide table is often typeset as two `<table>` elements under one
  `<table-wrap>` — the same rows, the left columns and then the right — and the projection
  read only the first, so the remaining columns were absent from the truth entirely. That is
  not a rounding error: it is **5.3% of the development corpus's table text**, sitting in
  halves no converter was ever asked to match, and every tool that *did* extract them was
  charged for emitting text with nothing behind it. Each `<table>` a wrap carries is now its
  own truth table, which needs no guess about whether the parts are stacked or side by side —
  merging them would have had to pick one and the structure figures would have inherited it.
  The caption stays on the first part, because the page prints it once.

  Found by auditing the table scoring path end to end, after three separate instrument
  defects surfaced in a single day. Two other checks in the same audit came back clean and
  are now pinned by tests rather than by memory: `colspan` text is not duplicated (a spanning
  cell is printed once and counted once), and table footnotes belong to the caption stream
  rather than to cell text. A third found a second latent bug — a table nested inside a cell
  had its rows counted as the outer table's *and* its text counted twice — which had zero
  incidence on either development corpus but is fixed here rather than left waiting for the
  article that has one.

  The lane's `SCHEMA_VERSION` moves to 7 with it. No payload key changes shape; the ground
  truth underneath every figure does, and the schema pin is what stops a projection edit from
  landing while the recorded artifact quietly describes an older one — a gap worth naming,
  because none of the three existing guards could see a truth change: the corpus pin hashes
  the manifest, the schema pin covered payload shape, and the published-figures test compares
  the page against the recorded file rather than against a fresh run.
- **benchmarks/pmc: a rewritten PMC housekeeping timestamp no longer fails the corpus
  pin.** The born-digital corpus pins every article by the SHA-256 of its bytes, and PMC
  rewrites a `pmc-last-change` timestamp in place — moving the digest while leaving every
  word of prose, every table and every reference untouched. The scheduled run on
  2026-09-15 aborted on exactly that: same byte count, different digest, and normalising
  the one element away made the files identical.

  Each manifest row now carries a second `xml_content_sha256`, taken with that element
  removed, and the manifest schema moves to 2. A byte mismatch is tolerated **only** when
  the content digest still agrees; the article is then named in
  `CorpusSnapshot.tolerated_drift` and in the recorded provenance, so a reading states
  whether it scored the pinned bytes or bytes accepted under tolerance. That payload
  change bumps the lane's schema to 8, which is why the reference artifact is re-recorded
  alongside it.

  The tolerance is deliberately one named element wide. Sweeping all 279 pinned articles
  found 14 drifted: 13 were the timestamp alone, and one was a real change — a DOI
  corrected to its full page-range form in a reference list — which still fails, because
  blessing it silently is the failure mode the pin exists to prevent. No PDF drifted at
  all.

  Each manifest records the digest it supersedes, so the pins cited by already-published
  readings stay traceable. Content digests were computed from verified pinned bytes for
  the development and tuned corpora; for seven articles in the held-out corpus no pinned
  copy survives locally, so theirs were taken from the served bytes and are listed in that
  manifest as inferred rather than passed off as verified.
  ([#509](https://github.com/thomas-villani/all2md/issues/509))

## [1.14.0] - 2026-08-27

### Added

- **OmniDocBench lane: per-data-source strata** (#257). The scanned-page payload now
  reports every dimension per corpus stratum (newspapers, notes, slides, textbooks,
  papers, …) alongside the whole-corpus mean, which could not say *where* a score was
  earned or lost. Strata are evidence, not identity: the gate does not compare them and
  a baseline never copies them.
- **Third-party comparison lane** (`benchmarks/comparison/`): scores pymupdf4llm and
  Docling with the PMC lane's own text-survival and invented-text instruments, on the
  held-out 110-article corpus, with every tool's markdown re-parsed through one
  normalization path. Ships the 2026-08-19 reading (`results-2026-08-19.json`), pinned
  baseline versions, and a lost-block diff (`lost_blocks.py`) that names the truth
  blocks a baseline recovers that all2md loses — the diff that produced #405 and #406.
  Run by hand only; never in CI.

### Changed

- **benchmarks/omnidocbench: oracle schema version 6 → 7, with a re-recorded baseline.**
  #443 widened `_semantic_blocks` to admit any container of inline text, which changes what
  the AST-side projection can see. The version was deliberately held at 6 at the time,
  because the widening provably cannot reach this lane — it projects the PDF parser's AST,
  which emits no definition lists and wraps every list item in a `Paragraph`, and 8 of 8
  sampled corpus PDFs projected byte-identically across the change. It moves now because a
  baseline has been re-recorded alongside it, which is the only way it may move: the gate
  compares this constant against the version its `baseline.json` carries, so changing one
  without the other reports identity drift instead of a fidelity result.
- **Born-digital lane re-recorded, and the fidelity page with it.**
  `benchmarks/pmc/reference.json` now holds the CI reading taken at `a83600a`. Against the
  reading v1.13.0 shipped with, on the same corpus pin and the same runner, so every
  movement is the parser's: recall of what is attainable 94.7% → **98.9%**, tables 69.1% →
  **82.7%**, titles 92.5% → **98.9%**, text blocks 97.2% → **99.4%**, supported share
  92.9% → **95.5%**, and novel share 1.00% → **0.43%** — less than half the text invented
  per emitted n-gram. Table recall moved on detection committing to borderless
  *booktabs*-style grids and on the row-fold repair in #449; the recall and precision gains
  are #405, #435, #441, #451 and the two column repairs in #445/#450 and #440. Every
  published figure on `docs/source/benchmarks.rst` is updated against the new artifact,
  including two the inventory does not gate.

### Fixed

- **PDF: side-by-side columns no longer interleave line-by-line** (#405). Journal
  reference pages print two columns with a 15–18pt gutter — under the 20pt threshold —
  so the split never fired and the y-sort shredded every entry into the other column.
  Three fixes, each behind structural evidence: a *channel* detector admits a
  sub-threshold gutter only when an x-interval untouched by any block separates enough
  y-overlapping content on both sides; blocks PyMuPDF fused *across* the gutter are
  resegmented line-band by line-band (an undetected table cannot split — its bands are
  many and narrow); and a word hyphenated at a block seam ("transcrip- tion") is joined
  when the paragraphs merge. On the PMC dev corpus: 254 → 97 missing attainable
  blocks (titles 171 → 28), zero blocks newly missing, table blocks untouched.
- **Benchmark oracle: bound captions count as text again** (#406). The shared AST
  projection read children only, so a caption the parser correctly bound to
  `Figure.caption`/`Table.caption`/`Image.caption` vanished from measurement — recall
  *fell* as figure binding improved, and 101 of the 103 "lost" captions on the held-out
  corpus were in the output the whole time. Captions now project as text blocks on both
  lanes (PMC schema 6, OmniDocBench oracle schema 6), and both evidence artifacts are
  re-recorded against the corrected instrument.
- **PDF: wrapped table cells no longer shred into one row per printed line.** The
  word-gutter grid emitted every printed line as a table row, so a cell wrapping to
  a second line split mid-sentence — and the old repair (merge when the leftmost
  well-filled column is empty) was blind to three measured shapes: middle-aligned
  cells that fill every column on continuation lines, wraps living *in* the anchor
  column itself, and row-label columns too sparse to qualify as the anchor. Rows are
  now recovered from three guarded signals: a jump in the inter-line gaps names the
  rows geometrically (abandoned whole when it would fuse adjacent numeric rows, or
  stack three-plus separate cells into one column of a merged row); a line filling
  exactly one column tighter than the table's median gap folds up as a wrap; and the
  anchor column may be sparse (down to 20% fill) when the merge it implies survives
  the same fusion guards and introduces no content in columns its row start left
  empty. On the PMC dev corpus: 34 → 26 attainable table blocks below the recall
  bar (table-block recall 69.1% → 76.4%), dense single-line tables byte-identical.
- **PDF: `find_tables()` grids no longer trust `Table.extract()`'s text assembly
  blindly.** Two damage classes measured on the PMC dev corpus, both inside grids
  whose geometry the ruling lines corroborate: cell text clipped mid-character
  ("Contro", "0.7" for 0.75 — much of it numeric, which the letters-only split-word
  guard ignores by design), and wrapped cells shredded into one row per printed
  line. Extracted grids are now checked both ways — for tokens the page does not
  contain (the existing fragment test, run on every strategy) and for page words
  the grid lost (a new digit-aware containment test) — and on failure the cell
  text is rebuilt from the page's own word boxes, which cannot be cut by
  construction; a rebuild that comes back lighter than the extract is discarded
  (rotated pages put cell rects and word boxes in different coordinate frames).
  Logical rows are then recovered with the same guarded continuation merge the
  word-gutter path uses, with two find_tables-specific guards: overlapping row
  bboxes (row spans) disable the merge outright, and — because find_tables row
  boxes tile, leaving gap geometry inert — a line only folds upward when its
  filled columns are a subset of those its row already fills, keeping two-tier
  headers apart. On the PMC dev corpus: 26 → 25 attainable table blocks below the
  recall bar (table-block recall 76.4% → 77.3%), mean per-table text survival
  0.837 → 0.853, no table regressing across the bar.
- **PDF tables: a stray gap no longer defines what counts as a row** (#438). Row grouping
  separates wrapped lines from row boundaries by the jump in inter-line gaps, but a
  vertically centred multi-line cell prints *three* gap populations, not two: lines from
  different columns interlace and go negative, a tall cell's own successive lines merely
  abut, and real rows are separated by padding. Worse, the jump candidates are *distinct*
  gap values, so a single stray gap could sit below the whole population and take the
  threshold with it — on the held-out corpus's largest table one −7.95pt gap below a
  cluster of 52 at −3.21pt turned 97 printed lines into 89 rows with nothing merged at
  all. Jumps are now tried in order and the first whose grouping is not mostly half-empty
  rows wins: the grouping is judged by what it produces rather than by the gap statistics
  that proposed it.
- **PDF: a single block printed across the gutter no longer erases a two-column page**
  (#440). The channel test merges the blocks' x-intervals and reads the complement as the
  gutter, which is all-or-nothing: one block bridging it fuses the two runs, the page has
  no channel at all, and it is read line by line in y — so both columns interleave and
  every adjacency dies, even though dozens of blocks on each side agree where the gutter
  is. #445 and #450 handled the common culprit, page *furniture*, by trimming bands off
  the ends; a block in the middle of the body is not reachable that way, because no band
  trim will ever discard it. A last-resort search now asks the question the other way
  round — for each candidate x, how many blocks does it cut? — and tolerates one crosser.
  Three guards keep it honest. The page must name exactly **one** gutter: several is the
  signature of an undetected table rather than a layout, and one held-out page offers
  twelve. The two sides must be **columns**, comparable in width: a title page sets its
  affiliations 123pt wide beside a 317pt abstract, and reading that as two columns hoists
  the introduction above the article's own title (distance from the page centre does *not*
  separate the two — the sidebar and a genuinely repaired reference page sit 8.9% off it
  each). And it runs only after every other detector has read the page as a **single
  column**, because that single-column reading is the defect it repairs; run any earlier
  it overrides the gap fallback on five pages and costs 20 supported n-grams. Across the
  110-article held-out corpus it moves 4 pages of 1,184, all of them from one column to
  two, for **+31 supported n-grams and one block's containment rising 0.93 → 1.00**, with
  no article and no block worse. Nothing is discarded: the crossing block is still
  emitted, and every block on the page still votes.
- **PDF: a footer printed close to the body no longer vetoes the column split** (#440). The
  trim that stopped page furniture erasing a tight-gutter column channel banded the page at
  24pt of clear space. Ten held-out pages set their footer 8.6–11.5pt below the last line of
  text — tighter than the gap above many a table row — so the trim could not see them and the
  page was read line-by-line in y, interleaving both columns. No measure of clear space can
  separate the two cases; height can. Furniture prints a line or two, the body prints the
  page, so a trim is now admitted by the share of the page's printed text it discards, and
  it must cut at a band boundary rather than between arbitrary blocks. Measured against JATS
  ground truth on the 110-article held-out corpus: 10 pages split that did not, 14 lost
  blocks come back (13 of them reference titles), no block's share falls, and 36 of the 43
  re-converted articles project byte-identically.
- **PDF: a list item keeps the lines it wraps onto** (#442). Paragraph assembly refused any
  merge touching a list item. That is right for two *items*, but it also stranded every line
  a long item wraps onto — and a numbered bibliography is a list of long items, so a
  reference's title and journal arrived as separate blocks from its authors, and the
  hyphenation repair that runs at a merged seam never got the chance to run. Measured over
  8,183 merge decisions on twelve dev-corpus articles, 151 of the 325 blocks that end
  mid-sentence are stranded this way, and 98% of them sit 0.5–3.8pt below the item — the
  same geometry as the wraps already merged (median 1.98pt, 95th percentile 3.67pt). A
  continuation now joins its item on that geometry; a new list item never merges, and
  neither does a block starting *above* its predecessor, which under a list item is a page
  or column break rather than a wrap. Across those twelve articles: blocks 1,262 → 1,066,
  blocks ending mid-sentence 412 → 257 (32.6% → 24.1%), median words per block 15 → 23.
- **Benchmark oracle: a container of inline text counts as text again** (#443). The shared
  AST projection recognised block types by name and recursed through everything else, so a
  node holding inline content *directly* — with no `Paragraph` wrapper — fell through the
  walk and contributed nothing. `DefinitionTerm` is the shape that exposed it: the term
  vanished while its sibling `DefinitionDescription` survived, and survived only because it
  happens to wrap its own content in a `Paragraph`. The projection now admits any container
  of inline text by that *shape* rather than by a list of type names, so the next node built
  the same way cannot reproduce the bug in silence — while comments, which carry text but
  never print, stay excluded. On the held-out 110-article corpus this recovers 130 words
  across 3 all2md files and 1 word of docling's, and **5 of the 113 blocks the 2026-08-23
  lost-block census attributed to conversion defects turn out to have been emitted
  correctly all along** — 3 of them titles. Both PDF lanes are unaffected: the PDF parser
  emits no definition lists and wraps every list item in a `Paragraph`.
- **PDF tables: a section heading is no longer folded onto the row above it** (#448). The
  first cut of #438 also folded any half-empty line group into a neighbour it abutted. A
  heading row *inside* a table — "Gender", with the indented "Male"/"Female" rows beneath
  it — fills one column and leaves the rest empty, which is exactly the shape of a wrapped
  fragment, so it was swallowed: its label fused onto the previous row's data and every
  value below it came out under the wrong heading. Silently mislabelled data is worse than
  the shredding the fold was meant to repair, and geometry cannot separate the two cases —
  one affected table prints a single body gap value, 1.56pt, for headings and data rows
  alike. The fold is removed; the gap-jump selection it shipped alongside is kept. Measured
  against JATS ground truth, removing it restores table content exactly on the born-digital
  corpus (7 pages that regressed recover, none lose) and improves the held-out corpus the
  fold was tuned on, where it had cost 5 table pages against 3 gained.
- **PDF: a figure or a keywords box is no longer detected as a table that swallows the
  prose beside it** (#451). A journal first page prints its keywords next to its abstract,
  a peer-review page prints a reviewer's comments next to an author's response, and a
  magazine prints a figure between two columns of body text. The whitespace separating
  them is a real gutter, so the grid the detector builds is sound and only its *content*
  says the region is not a table — the abstract arrived as a table cell, and where the
  region spanned two columns they interleaved line by line inside that cell. Three signals
  must now agree before a grid is condemned: one cell of 60+ words carrying three or more
  sentence terminators, that cell holding 60% or more of the grid's text, and a median
  filled cell of 5+ words. No two of them suffice. Censused over the 411 tables emitted
  across the dev and held-out corpora, twelve grids hold a long prose cell, and *dominance
  orders two of them backwards*: a real 6×5 data grid that absorbed a figure caption
  dominates more (70%) than an abstract printed beside its author affiliations (69%). The
  median cell length divides that pair — values are one word, an affiliation list is
  forty-nine — and dominance divides both from a real clinical table whose three parallel
  case descriptions leave no cell dominant. Together they take all ten defective regions
  and none of the other 401 grids, and the verdict does not move across any of the 81
  threshold combinations tried. Rejected regions are demoted to paragraphs, never dropped:
  text inside a table's bbox is removed from the ordinary text blocks before the table is
  validated, so a guard that returned nothing would delete the region rather than fall
  back to prose. The guard runs on both the ``find_tables()`` and word-gutter paths, which
  is where the two shapes respectively arrive.
- **benchmarks/pmc: a cold corpus cache no longer rejects its own directories** (#455).
  Materializing more than one article ran the workers concurrently, and each called
  ``mkdir(parents=True)`` on the shared ``articles/`` parent. ``Path.resolve()`` normally
  strips Win32's ``\?\`` extended-length prefix before returning, but that strip is
  verified against the filesystem and the verification fails while a sibling directory is
  being created — so one worker resolved ``\?\C:\cache\…\PMC1.1`` while the corpus root
  resolved to plain ``C:\cache\…``. ``relative_to`` compares path *parts*, and the
  prefixed spelling begins with ``\?\C:\`` rather than ``C:\``, so the containment check
  reported that a directory had escaped the root it was plainly inside. The check now
  compares one spelling of each path. It was only ever a cold cache and only ever more
  than one article — a single article materializes on the calling thread, and once
  ``articles/`` exists there is no ``mkdir`` left to race — which is why it read as a
  Windows flake rather than a defect. Scoring any manifest subset on a cold cache failed
  outright; ``test_a_withdrawn_article_does_not_disturb_the_others`` was intermittently
  red for the same reason.
- **PDF: a display equation's variables are no longer emphasised one glyph at a time**
  (#456). An equation is typeset glyph by glyph — each variable, operator and bracket piece
  its own span in its own font — and an italic variable is italic *because it is a
  variable*. Wrapping each one separately produced ``*e* *c* *e* *S* *m* *R*``: markup
  asserting that a dozen single letters are each stressed, which is neither what the page
  means nor anything a reader or a model can use. A line is now recognised as part of a
  display equation when two things hold together — it carries math evidence (30%+ of its
  spans in a symbol or TeX math font, or a Private Use codepoint anywhere in it) and it is
  at most six words. Either test alone claims real prose: 36 corpus lines of 11–24 words
  carry a symbol span while being sentences merely *about* mathematics, and a page is full
  of short italic lines. Because the evidence is not spread evenly down an equation — one
  line carries the operators in a symbol font, the next only the variables in the ordinary
  text italic — a block whose lines are half equation lines carries the rest with it.
  Measured over 9,417 lines of three equation-heavy articles and two without: 99% of
  evidence-bearing lines hold two words or fewer, the first prose line to carry evidence
  holds ten, and every word cap between 3 and 8 admits the same lines and no prose at all.
  Across the three articles this removes 1,154 emphasis markers; both control articles are
  byte-identical, and prose that names its variables in italics — ``mass (*m*), velocity
  (*v*), charge (*e*)`` — keeps them.
- **PDF: an equation split across several blocks is now recognised as one equation**
  (#456). PyMuPDF splits a display equation wherever its glyphs stop lining up, so the
  operators land in one block, the variables in the next and a lone subscript in a third.
  Only some of those blocks carry font evidence; the rest are indistinguishable from prose
  by any test applied to them alone, so ``equation (19b)`` still arrived as
  ``*e* *c* *e* *S* *m* *R*`` after the per-block fix. Which blocks belong to an equation
  is now decided for the whole column: blocks that carry their own evidence seed the
  answer, and the seeds spread to a neighbouring *glyph run* — a block of more printed
  lines than words, which is what a column of stacked glyphs looks like — printed hard
  against one. Spreading is transitive, so an equation reaches its far side one block at a
  time, and it stops at the first block that reads as text. Both halves of the test are
  needed: on a page a third of which is equations, contiguity alone takes 764 blocks
  rather than 367 and whole sentences among them, while the glyph-run signature alone
  admits table data rows — ninety-nine of them in a dev-corpus article with no equations.
  Together, over twenty-six articles, they admit 367 blocks across the five that carry
  display equations and none at all across the twenty-one that do not; the distance test
  is what keeps a running head, shredded the same way, out of the first equation below it.
  This removes a further 1,562 emphasis markers — PMC3000079.1's count more than halves,
  2,828 to 1,490 — while three control articles are byte-identical and prose italics
  (``*Int. J. Mol. Sci.*``, ``*zitterbewegung*``) are untouched.
- **`SECURITY.md`'s hardening recipes now run.** Every one of the five "best
  practices" examples failed on import or construction: `validate_file_path` does
  not exist, `NetworkFetchOptions.enabled` is `allow_remote_fetch`,
  `HtmlOptions.network_fetch` is `network`, `HtmlOptions.sanitize_html` is
  `strip_dangerous_elements`, `BaseParserOptions.max_file_size` does not exist,
  and `ArchiveOptions` has none of `check_zip_bomb`/`max_archive_size`/
  `max_extracted_size`. A reader who copied the remote-fetch or sanitization
  recipe got a `TypeError`, not the hardening they asked for. All five now use
  the real API and are executed as written. The document also claimed a
  configurable per-file size limit, which the library has never had — the real
  cap is `max_asset_size_bytes` on extracted and fetched assets — and undercounted
  the core dependencies at two.
- **The documented GitHub Action pin moves with the release.** `README.md`,
  `docs/source/github_action.rst` and `action.yml` all showed
  `thomas-villani/all2md@v1.10.1`. The action resolves the library version from
  the tag it was referenced by, so copying the documented snippet gated your
  documents with all2md 1.10.1 — three releases behind — while the surrounding
  prose explained that the pin is what keeps thresholds meaningful. The pin is now
  a `bump-my-version` target, so it cannot fall behind again.
- **Sphinx no longer advertises image input.** `docs/source/index.rst` listed
  "Images (PNG/JPEG/GIF)" as a supported format. There is no image parser and
  `image` is not a `DocumentFormat`; a PNG falls through to the plain-text
  fallback and comes back as mojibake.
- **The converter comparison in `README.md` is dated and caveated.** It quoted the
  superseded 2026-08-19 reading (0.84% / 5.5% / 2.9%) as "the 2026-08 reading"
  when the lane now holds two, and described the corpus as one "the development
  work has never tuned against" — no longer true, since the column-layout work
  released since was developed against it. The figures are now the 2026-08-23
  reading, carrying both caveats.

### Security

- **The Semgrep gate now scans `benchmarks/` as well as `src/`** (#328). The first
  working run of the gate (#325) scoped it to `src/` and parked 16 findings outside
  shipped code for triage. Triaged: the two benchmark corpus fetchers already parse
  third-party XML through `defusedxml`; their one remaining `urlopen` against a fixed
  https host and the annotation-only `xml.etree` import carry per-line suppressions
  with the reasoning beside them. `tests/` and `stubs/` are excluded in
  `.semgrepignore` -- the findings there are audit-rule hits on localhost test
  servers, fixture XML and a content-hash MD5, none of which ships or sees untrusted
  input -- with the exclusion documented next to the entry rather than as eleven
  inline comments. The scan is widened to the repository root and verified clean.

## [1.13.0] - 2026-08-19

### Added

- **Figures carry a caption: `Image.caption`.** `Image` had `url`, `alt_text`, `title`,
  `width` and `height` and no way to record the text printed *beside* a figure, so two
  parsers had independently worked around the gap by writing captions into `alt_text`.
  Those are different things — alt text substitutes for an image nobody can see, a caption
  sits next to one everybody can — and an image with both had to give one up. The field is
  typed `str | None` to match `Table.caption` and sits in the same position on the node.
  Formats with a native spelling now use it: AsciiDoc's block title, reStructuredText's
  `figure` directive (an image directive is promoted when it has a caption), HTML's
  `<figure>`/`<figcaption>`, and MediaWiki's trailing caption field. Markdown has no caption
  syntax, so it reuses the two-part device built for table captions in
  [#237](https://github.com/thomas-villani/all2md/issues/237) — a visible italic line plus a
  marker comment naming it a caption — with the caption placed *below* the figure, since
  that is where a figure's caption is conventionally set. The AsciiDoc and HTML parsers read
  their own spelling back, so those round-trip too.
  The PDF parser does **not** populate the field yet. Its caption detector was, at the time
  this field landed, a regex over a fixed 50pt band whose fallback accepted any capitalised
  text under 200 characters — on 20 cached research PDFs only 44 of the 155 strings it
  returned even began with a figure cue. Since `include_image_captions` defaults to `True`,
  binding that output to a field the renderers now print would have put spurious italic
  caption lines under most extracted images. The detector has since been rebuilt on the
  layout model's `caption` regions (see **Fixed**); routing its result into this field is
  the remaining step, and will be graded against the figure-binding oracle rather than
  assumed.
  ([#338](https://github.com/thomas-villani/all2md/issues/338))
- **The AST has a home for figures: a `Figure` block container with children
  and a caption.** A figure is not always one image — multi-panel journal
  figures embed one raster per panel, LaTeXML wraps every arXiv table in
  `<figure>`, and a vector-drawn PDF figure has a caption and no raster at all,
  which `Image.caption` alone could not represent
  ([#338](https://github.com/thomas-villani/all2md/issues/338)). `Figure` holds
  block children (possibly none) plus an optional `caption: str`, mirroring
  `Table.caption`. All 16 renderers emit it — natively where the format has a
  spelling (HTML `<figure>`/`<figcaption>`, reST's `figure` directive, LaTeX's
  `figure` float, AsciiDoc block titles, org `#+CAPTION:`), children plus an
  italic caption line elsewhere — and Markdown round-trips it through an
  extent-based variant of the #237 marker device (`<!-- all2md:figure -->` …
  `<!-- all2md:figure-caption -->`/`<!-- all2md:figure-end -->`). The HTML
  parser gains an opt-in `figures_parsing="figure"` mode that reads
  `<figure>` back as the container (made the default in a separate change,
  noted below); the PDF parser does not emit `Figure` yet — that follow-up is
  its own deliberate change. `NodeVisitor.visit_figure` is
  concrete rather than abstract (the `visit_mark` precedent), so third-party
  visitors degrade to the figure's children instead of crashing; the
  `figure:`/`image:` extraction selector now returns a multi-panel figure as
  one figure rather than N images.
- **The PDF parser emits `Figure` containers.** A captioned raster is now
  wrapped in a `Figure` with the caption on the container (it used to ride on
  `Image.caption`, both unreleased), panels grouped by a layout `picture`
  region or an identical detected caption fold into one multi-panel figure,
  and a `picture` region holding no raster at all — a vector-drawn chart —
  becomes a caption-only `Figure`, because the caption is the only record the
  figure exists ([#338](https://github.com/thomas-villani/all2md/issues/338),
  [#340](https://github.com/thomas-villani/all2md/issues/340)). The `picture`
  region also rescues captions the per-image search cannot reach: a stacked
  panel's below-band finds the next panel, not the caption, while the region's
  extent ends where the caption starts. Caption body-copy suppression now
  follows emission: when OCR replaces a page or `image_placement_markers` is
  off, no figures are emitted and caption paragraphs are no longer dropped
  from the text. Measured on the 12-article PMC born-digital sample,
  `figure_binding` rose 0.47 → 0.56 (19 of 34 captions bound, both controls
  held at zero); the newly bound captions leave the prose stream, the same
  trade every bound caption already makes. The PMC oracle now counts a
  `Figure` container once — not once per panel — matching JATS `<fig>`
  granularity.
- **The PDF parser recovers borderless tables from word-box gutters.** Layout-predicted
  table regions that PyMuPDF's strategies could not grid — 56 of the 63 tables missing
  from the born-digital corpus, every one shredded by the text strategy and then
  correctly refused by the split-word guard — now get a third pass that builds the grid
  from the page's own word boxes: columns from vertical bands no word crosses, whole
  words assigned to the column holding their center, wrapped cell lines folded into
  their logical row with hyphenation repair across the join
  ([#386](https://github.com/thomas-villani/all2md/issues/386)). Cut and space-joined
  words are impossible by construction. Three measured guards keep prose out: a grid
  needs three-plus columns (one gutter is what any two-column layout has), a
  sequential-integer column beside sentence-length cells reads as a numbered
  bibliography and demotes to prose (gridding one scrambles every citation), and a
  region of predominantly rotated words is declined in favor of the rotation-aware
  prose path. Measured on the 12-article PMC sample: tables emitted rose 12 → 30 of 32
  expected, `table_content_similarity` median 0.000 → 0.88, `table_structure_similarity`
  median 0.000 → 0.73, with whole-article attainable recall at 0.941 (baseline 0.951 —
  a table's cell stream breaks a few truth blocks' n-grams that its prose form kept)
  and both wrong-article controls at zero.
- **The PDF parser recovers rotated (landscape) tables in their own frame.** The
  word-gutter pass declined any region whose words were predominantly taller than
  wide, because gridding a rotated table in page coordinates scrambles its reading
  order — measured, a 28x4 truth table came back 8x12 with its containment destroyed.
  Declining was the right call and the wrong ending: on the PMC born-digital corpus,
  3 of the 13 still-missing tables were genuine landscape tables behind exactly this
  guard ([#389](https://github.com/thomas-villani/all2md/issues/389)). Such regions
  now go through the same gutter sweep with their boxes transposed into the table's
  own frame. Transposing is a reflection, so one axis always runs backwards for one
  of the two rotation directions — undecidable from the boxes alone, so both axes are
  checked against PyMuPDF's own stream order, which holds the words as they read, and
  mirrored where they disagree; getting that wrong would not mis-shape the grid but
  reverse its rows or columns, putting every cell in the wrong place. Dispatch demands
  stronger evidence than the old decline did: a word counts as rotated only when its
  box is taller than wide by a measured margin (real rotated table words sit at median
  aspect 2.5–2.7, a mixed-orientation region that must not be transposed at 1.05),
  because transposing upright text manufactures perfect fake "gutters" out of its line
  spacing. Ambiguous regions are still declined to the prose path, exactly as before —
  including the fourth rotated table in the deficit, whose orientation evidence is
  genuinely mixed.
- **The word-gutter table pass admits two-column grids.** A single gutter is what any
  two-column layout has, so the pass shipped refusing it outright -- and that refusal
  cost the 4 real two-column tables still missing on the PMC born-digital corpus
  (`Questions | Answers`, `Male patients | 226 (69.8%)`) to save junk the downstream
  guards were already catching ([#389](https://github.com/thomas-villani/all2md/issues/389)).
  Measured, the corpus's whole two-column population is 12 regions: the 4 real tables,
  7 numbered reference lists, and 1 chart whose axis ticks and legend grid perfectly.
  Six reference lists were already condemned by the bibliography guard; the seventh
  numbered its entries `2)`, a spelling the guard's integer pattern now counts. The
  chart is caught by a new drawing-density gate that runs only at the two-column tier:
  a chart's labels float over its plot's vector paths (541 in the measured region)
  while a borderless table has at most its own rules (0-4 in all four real ones).
  Wider grids carry two aligned boundaries, which chart labels do not produce, so no
  established path changes.

### Changed

- **Removed an unreachable second block-processing pipeline from the PDF parser.**
  `_process_text_region_to_ast` and the five helpers it alone called
  (`_process_text_blocks_to_nodes`, `_process_blocks_line_text`,
  `_process_blocks_line_monospace`, `_apply_column_detection` and
  `_merge_columns_for_reading_order`) had no callers anywhere in the package or the test
  suite. They were a near-duplicate of the live per-block path that had drifted away from
  it — same responsibilities, different rotated-text, code-block and heading handling — so
  reading them gave a misleading picture of what the parser actually does, and any fix
  applied to one copy silently missed the other. No behaviour changes: nothing called them.
- **Removed `enrich_metadata_with_conversion_info`** (`utils/metadata.py`). A repo-wide
  search found no reference to it outside its own definition — not imported, not exported,
  not called from any parser, test, or script. ~85 unmaintained lines, including a
  stream-position trap for file-like input. No behaviour changes: nothing called it.
- **HTML `figures_parsing` now defaults to `"figure"`.** A `<figure>` element
  parses to the `Figure` AST container introduced alongside
  [#338](https://github.com/thomas-villani/all2md/issues/338) — children plus a
  `caption` — instead of degrading to a `BlockQuote` with the caption folded
  into its prose. Callers that read the caption as paragraph text should read
  `Figure.caption`; the previous behaviour remains one option away
  (`figures_parsing="blockquote"`). With the default flipped, the generative
  figure round-trip gate now covers HTML alongside `ast` and `markdown`.
- **Default options no longer drop every PDF figure silently.** The default
  `attachment_mode="alt_text"` returned before extracting anything, so a journal
  PDF's figures left no trace — a 23-page arXiv paper with 251 embedded rasters
  produced zero `Image` nodes ([#340](https://github.com/thomas-villani/all2md/issues/340)).
  The mode now runs a decode-free geometry pass and emits the figures that carry
  a detected caption, as URL-less `Image` nodes whose caption renders through
  the caption marker device. Uncaptioned images stay suppressed under that mode:
  with no bytes and no caption, an `![alt]()` placeholder is noise, which was
  the sound half of the old rationale
  ([#338](https://github.com/thomas-villani/all2md/issues/338)). No pixmap is
  decoded on this path, so the default mode keeps its performance edge over
  `save`/`base64`. Vector-drawn figures still yield nothing — they emit no
  raster placement to hang a caption on, and reaching them is #338's
  caption-bearing container, deliberately not attempted here.
- **Changelog entries are now written as `changelog.d/` fragments, not as edits to
  `CHANGELOG.md`.** Every branch appended its entry to the same place in the same
  file — under `## [Unreleased]`, at the end of the same `###` section — so any sweep
  landing more than one PR hit a conflict in `CHANGELOG.md` on every merge after the
  first, and resolving it by hand next to two thousand lines of prose is exactly the
  situation in which an entry gets dropped. A PR now adds
  `changelog.d/<slug>.<category>.md` holding the bullets it wants published; two
  branches never write the same lines because they never write the same file.
  `scripts/compile_changelog.py --version X.Y.Z` folds the fragments into a new
  released section at release time, updates the link references at the bottom of the
  changelog, and deletes what it consumed; `--check` validates fragments without
  writing. Entries already sitting under `## [Unreleased]` were deliberately left
  there rather than migrated: the compiler merges hand-written content and fragments
  into the same sections by design, so the two styles coexist and nothing had to be
  rewritten to adopt this. towncrier and scriv were both rejected — they rewrite the
  whole changelog with their own newline and formatting conventions, which would turn
  a two-line release edit into a whole-file diff and flatten the long-form entries
  this project writes. Nothing enforces the fragment yet; adding a CI check that a PR
  touching `src/` carries one is a separate decision.
- Re-recorded `benchmarks/pmc/reference.json` on post-merge `main` and brought every
  figure on the fidelity page up to date with it. The tables story inverted: 164 tables
  emitted against 121 expected (was 92), with the surplus mostly continuation tables the
  expected count does not yet credit, and table-block text recall fell to 69.1% (was
  83.6%) because table text now routes through structured cell extraction instead of
  flowing out as prose — a trade the page now states instead of netting away. The page
  also documents the new 110-article held-out corpus and its first validation result.

### Fixed

- **A nested ordered list numbered from anything but 1 no longer collapses into the
  paragraph above it.** CommonMark lets only a `1.` ordered item interrupt a paragraph.
  The Markdown renderer put a nested list on the line straight after its item's text, so
  a sublist starting at `10.` — or at `0.` — was read back as more paragraph text and the
  entire sublist vanished: two `List` nodes went in, one came out, and the numbers ended
  up inside a sentence. This hit tight *and* loose parents alike, since loose rendering
  only put blank lines *between* items and never between a paragraph and the sublist
  *inside* one. The renderer now emits a blank line before such a sublist and renders the
  list containing it loose, which is what makes that blank line legal; the output is a
  fixed point, so the reparsed (now loose) document renders byte-identically. Renumbering
  the sublist from 1 was rejected: ordinal markers are real data — a PDF bibliography
  continues its numbering across list fragments, and rewriting it would silently falsify
  the citation numbers. **Formatting note:** a list gains blank lines between its items
  when one of them holds an offset-numbered sublist *after* some other block — that is
  the shape that was broken. A sublist that is an item's very first block sits against
  the marker, already reads as a nested list, and keeps its tight rendering. Lists with
  no offset-numbered sublist are untouched — tight stays tight, and the golden snapshot
  suite is unchanged.
- **A PDF's ruling-line table fallback no longer deletes the text of any region it
  rejects.** Text that falls inside a detected table's bounding box is removed from the
  page's ordinary text blocks *before* the table is validated, so that it is not emitted
  twice. The `find_tables()` path knows this and hands the region's text back as a
  paragraph from every one of its rejection branches. The ruling-line fallback —
  `_extract_table_from_ruling_rect`, which reads a page's stroked lines directly — did
  not: it returned bare `None` when extraction was switched off, when fewer than 2x2
  ruling lines were found, and from each of its sparsity, uniformity and dot-leader/TOC
  guards. Every one of those deleted the framed region's prose outright, and the
  conversion still reported success. On a synthetic page holding a stroked frame with one
  internal rule and a sentence inside it, `table_detection_mode="ruling"` produced *no
  output at all* — the 2x2 grid was 75% empty, the sparsity guard rejected it, and the
  sentence went with it. All five paths now return the region's text as a paragraph, the
  same way the `find_tables()` path does. `table_fallback_extraction_mode="none"` is
  included: it means "detect the region, don't build a table from it", and the region's
  text has already been excluded by the time it is honoured — but it is not counted as a
  table rejection, because nothing was rejected.
- **A PDF list no longer nests a parent item underneath its own child.**
  `_determine_list_level_from_x` assigned each newly seen indent the level
  `len(x_levels)` — arrival order — and never compared the x-coordinates to each other.
  The first list item of a run was therefore level 0 whatever its indent, and every new
  indent after it was one level *deeper* whether it lay to the right or to the left. A
  nested list that continues at the top of a column or page begins on a sub-bullet, which
  is routine in two-column typesetting; the sub-bullet took level 0, the genuine top-level
  bullet after it took level 1, and since the list builder reads a larger level as deeper,
  the parent list ended up nested inside its own child. Levels are now assigned by
  comparing x: within tolerance of an established indent is that indent's level, further
  right than all of them opens a deeper one, further left than all of them opens a
  shallower one, and an indent arriving between two known ones lands between their levels.
  The numbers are no longer 0-based or contiguous — they are an ordering key, and
  renumbering them would strand the levels the list builder has already recorded on its
  stack. A list run that starts on a sub-bullet now emits that sub-list in its own right
  rather than dropping it when the stack unwinds past its bottom. **Not** addressed: this
  is still blind to columns, so the first item of a right-hand column reads as deeper than
  anything in the left one.
- **A PDF page whose text cannot be read no longer disappears without a trace.**
  `_process_page_to_ast` wrapped its `page.get_text("dict", ...)` call in
  `except (AttributeError, KeyError, Exception): return []` — no log line, no degraded
  event, no progress event. A page that failed to extract was indistinguishable in the
  output from a page that was genuinely blank, and the conversion still reported success;
  worse, if every page tripped it, the document-level OCR safety net saw an empty document
  and could put a perfectly good text PDF through OCR. The failure is now logged at
  `WARNING` with the page number and the underlying exception, and recorded as a
  `page_text_extraction_failed` degraded event at `error` severity so it reaches the
  confidence report. The tolerance itself is unchanged and deliberate — one unreadable
  page must not cost the other four hundred, and the parser is driven with mock pages that
  cannot answer `get_text()` at all — so the page is still skipped rather than raising.
  The in-place `dehyphenate_blocks()` call, which had drifted inside the same `try`, has
  been hoisted out of it: it runs on blocks that were already read successfully, so a
  failure there is a bug in all2md rather than an unreadable page, and it was being
  laundered into the same silent empty page.
- **A framed text box no longer becomes a one-cell PDF "table".** `_pdf_tables` states
  that its caps "apply to both PyMuPDF's `find_tables()` output and our ruling-line
  detector since both can fire on the same false-positive shapes", and the `find_tables()`
  path enforces `MIN_TABLE_ROWS` x `MIN_TABLE_COLS` accordingly. The ruling-line detector
  did not: it asked only for two horizontal and two vertical lines, which is a *single
  cell*, so a stroked callout box that cleared the sparsity guard came out as one cell of
  prose wrapped in pipes — the exact shape those constants exist to reject. It now applies
  the same minimum to the grid the lines actually bound (`len(lines) - 1` per axis), and
  demotes what it rejects to a paragraph like every other guard. The same function had also
  re-hardcoded two shared thresholds as bare literals — `> 0.70` beside the imported
  `MAX_TABLE_EMPTY_RATIO`, `>= 5` beside `MIN_FILLED_FOR_UNIFORMITY_CHECK` — which happened
  to agree with them and would have drifted silently the first time either was retuned;
  both now read the constant.
- **Chunk character spans stay on the basis they claim under `--avoid-table-split` /
  `--avoid-code-split`.** Every chunk is stamped `char_basis="section_text"` — the span
  indexes the section's rendered Markdown — and that held only while a section was
  chunked in one piece. Segmenting a section around an atomic table or code block
  computed each segment's offsets against *that segment's* own text: the atomic piece
  got the constant span `(0, len(text))` and each prose segment restarted at 0. On a
  prose/table/prose section every chunk after the first therefore reported a span that
  overlapped its predecessors and, sliced out of the section text as documented,
  returned the wrong text — 45 of 119 chunks over this repository's README across five
  strategies. Each segment is now located in the section's own rendering and its windows
  shifted by that offset, so the spans are true, ordered and non-overlapping. Searching
  forward from the previous segment's end keeps two identically-rendered segments (two
  tables with the same cells) in document order. Rendering a fragment is not guaranteed
  to reproduce a substring of rendering the whole — footnote definitions, for one, are
  collected at the end of whatever document they are rendered in — so a segment that
  cannot be located keeps its segment-relative span and says so with a new
  `char_basis="segment_text"`, rather than reporting a section offset that is wrong.
  Check `char_basis` before slicing.
- **An unknown keyword argument passed beside an options object now warns instead of
  raising `TypeError`.** `to_ast`, `from_ast`, `to_markdown`, `convert` and `roundtrip`
  document a single rule for a keyword argument no options class has a field for: warn
  and drop it. That rule only ever ran on the branch where the caller passed *no* options
  object. Pass one — `to_ast(src, parser_options=MarkdownParserOptions(), bogus=1)` — and
  the kwargs went straight to `create_updated`, which is `dataclasses.replace`, so the
  same typo escaped as `MarkdownParserOptions.__init__() got an unexpected keyword
  argument 'bogus'` instead. The same branch could not reach a field of a *nested* options
  dataclass either: `network_timeout` lives on `options.network`, the no-options branch
  has always folded it in, and the with-options branch raised on it even though it is a
  perfectly valid option for that format. Both are now handled the same way on both
  branches, with the existing warning categories and wording.
  Related: the kwargs that `to_markdown`/`convert` pre-split were checked against the
  *detected format's* options class rather than the class of the options instance that
  actually receives them. Options classes inherit (`MboxOptions` is an `EmlOptions`) and
  parsers accept any subclass of what they expect, so a caller could legitimately pass an
  instance whose class is not the format's own — and a field of *that* class, such as
  `max_messages` on an eml parse, was dropped as "not for the formats in this conversion"
  and silently applied nothing. The split now uses the receiving instance's class when one
  is given.
- **An Org greater block containing a blank line is no longer torn apart.** The Org
  parser split a heading's body on blank lines and only *then* looked for
  `#+BEGIN_`/`#+END_` delimiters, so a block whose contents contained a blank line — an
  ordinary thing to write in source code, and the only way to write two paragraphs in a
  `#+BEGIN_QUOTE` — was cut into fragments before anything could see it was one element.
  The fragment holding `#+BEGIN_SRC` had no end delimiter, the fragments after it
  re-parsed as prose (complete with Org inline markup applied to code), and the fragment
  holding `#+END_SRC` printed that delimiter verbatim as body text: `#+BEGIN_SRC python`
  / `x = 1` / blank / `y = 2` / `#+END_SRC` produced a `CodeBlock` of just `x = 1`
  followed by a paragraph reading `y = 2 #+END_SRC`. Body segmentation is now aware of
  open blocks, the same way the file-property filter above it already was: a blank line
  inside a `#+BEGIN_x` region is content, and only a matching `#+END_x` closes it, so
  code that itself contains `#+`-prefixed lines stays intact. Because a greater block is
  an element in its own right, a delimiter now also bounds the elements around it when no
  blank line separates them — which additionally recovers text written directly after
  `#+END_SRC`, previously swallowed by the block and dropped. Affiliated keywords such as
  `#+CAPTION:` still attach to the block beneath them.
- **An Org list item's wrapped continuation line is no longer deleted.** `_parse_list`
  kept only the lines that matched a bullet or number marker and had no branch for
  anything else, so a line continuing an item's text onto the next line — how any
  reasonably long item is written — simply vanished. `- item one continues` /
  `  onto a wrapped line` / `- item two` produced a two-item list in which
  `onto a wrapped line` appeared nowhere at all, with nothing to indicate text had been
  dropped. A non-marker line now joins the preceding item's principal text separated by
  a single space, which is the rule the AsciiDoc parser was given for the same defect in
  [#343](https://github.com/thomas-villani/all2md/issues/343); a wrapped item and the
  same item written on one line now parse to equal documents. Nested items are still
  flattened to a single level — the loop strips each line before matching it, so the
  indentation that marks a sub-item is gone before the marker is read — and that is
  unchanged by this fix.
- **A single `;` in AsciiDoc prose no longer creates a description list.** The lexer's
  description-list pattern was `^(.+?);(?:\s+(.*))?$`, which matches an enormous amount
  of ordinary writing: `Alpha; beta gamma.` was lexed as the term `Alpha` with the
  description `beta gamma.`, a line merely ending in `;` became a bare term with no
  description, and a semicolon anywhere on a wrapped line broke the paragraph it belonged
  to in two — the text before the wrap staying a paragraph and the rest becoming a
  definition list. AsciiDoc has no such marker; its description lists are written `::`,
  `:::`, `::::` or `;;`. The pattern now requires the doubled `;;`, which parses exactly
  as `::` does, and the class docstring's `term::` or `term;` has been corrected. One
  existing test asserted the single-semicolon behaviour and has been updated: it encoded
  the defect rather than the language.
- **Words no longer fuse across a formatting change in run-based formats.**
  `group_and_format_runs` — the shared helper that turns a paragraph's runs into inline
  nodes for PPTX (and available to any run-based parser) — joined each same-format group
  and then called `.strip()` on it. The comment claimed this preserved inter-*run*
  whitespace, and it did; what it also removed was inter-*group* whitespace, which is the
  only thing separating the words either side of a formatting boundary. Runs
  `("This is ", plain)`, `("bold", bold)`, `(" and after.", plain)` therefore produced
  `Text("This is")`, `Strong([Text("bold")])`, `Text("and after.")` and every renderer
  emitted `This is**bold**and after.` — a bug that fired on every bolded, italicised or
  underlined span with a space next to it. Whitespace at a group edge is now collapsed to a
  single separating space and re-emitted; whitespace *inside* a group is still preserved
  verbatim, whitespace at the true edges of the run sequence (the paragraph boundary) is
  still dropped, and a whitespace-only group between two content groups collapses to one
  space rather than vanishing. The separating space is always placed *outside* any
  formatting wrapper — on an adjacent plain `Text` node where there is one, otherwise as its
  own `Text(" ")` node — because a space inside emphasis markers (`**bold **`) is not valid
  markdown. The PPTX text extractor's own compensation for the old behaviour (strip each
  run, then re-append a trailing space) has been removed now that it is not merely redundant
  but harmful: it dropped *leading* run whitespace, which the helper needs in order to see
  the boundary. The hyperlink-segment path keeps its separate boundary-space handling, since
  the helper is called once per link segment and cannot see across two of them.
- **`MarkdownRendererOptions.max_line_width` and `table_alignment_default` now do
  something.** Both fields carried help metadata, so both surfaced as CLI flags and in the
  generated options documentation, and the Markdown renderer read neither — setting them
  changed nothing at all. `table_alignment_default` is now used for columns that state no
  alignment of their own: the default `"left"` still writes a bare `---` (a column with no
  alignment is left-aligned anyway, and spelling it `:---` would rewrite every table this
  renderer has ever emitted), while `"center"` and `"right"` write `:---:` and `---:`. A
  column with an explicit alignment is unaffected. `max_line_width` (still `None` by
  default, meaning no wrapping and byte-identical output) now soft-wraps paragraph prose,
  and only paragraph prose — code blocks, tables, headings, link destinations and reference
  definitions are never touched. The wrap is deliberately timid: a paragraph containing a
  code span, a link or image destination, a reference label, an autolink, raw HTML or math
  is left unwrapped rather than broken at a guess, and a break is never taken in front of a
  word that would make the continuation line reparse as a new block (`-`, `#`, `1998.`, and
  friends). Note that soft-wrapped lines come back as soft line breaks when reparsed, which
  is what a soft wrap means.
- **Table and figure captions are escaped before being wrapped in the `*...*` caption
  device.** Markdown has no caption syntax, so a caption is rendered as a single-emphasis
  paragraph plus a marker comment naming it a caption. The caption text was interpolated
  raw, so its own metacharacters closed that emphasis early: `Sales *2024* results` rendered
  as `*Sales *2024* results*` and round-tripped to `Sales 2024 results`, the literal
  asterisks silently deleted. Shapes that left the paragraph with more than one child failed
  the parser's single-`Emphasis` test outright, which lost the caption *and* leaked a stray
  italic paragraph plus the `<!-- all2md:table-caption -->` comment into the AST. Captions
  now go through the renderer's normal text escaping (and, like a table cell, have any
  newline flattened, since one would end the caption paragraph and break the marker triple);
  the ordinary text unescape on reparse gives the original string back.
- **A line break inside a Markdown table cell or heading no longer destroys the block it
  sits in.** `visit_line_break` emitted a real newline (`"\n"`, or `"  \n"` for a hard
  break) whatever the surrounding context was, and cell rendering escaped pipes but never
  newlines. A cell holding a hard break therefore rendered as `| line1  <newline>line2 | b |`,
  which splits the pipe row: the table reparsed with *zero* data rows and the remains
  became a stray paragraph. The same break in a heading ended the heading early and dropped
  everything after it into a paragraph of its own. Cells and headings now render their
  inline content in a single-line context: a hard break becomes `<br>` (GFM's spelling
  inside a cell, which our Markdown parser keeps as inline HTML in the cell it belongs to)
  and a soft break — a source-wrapping artifact — becomes a space, matching what the CSV
  renderer already did with the same nodes. Newlines arriving from anywhere else (a `Text`
  node with an embedded newline, multi-line raw inline HTML) are flattened to a space as a
  backstop. The ASCII-art table fallback gets the same treatment, since a newline broke the
  grid it was being measured for. Line breaks in paragraphs are unchanged.
- **A Markdown block quote nested in a list item is no longer indented twice.** The quote's
  children were rendered to a string while the list item's marker-width indent was still
  active, so a child paragraph already carried that indent; the quote then prefixed
  `"{indent}> "` onto the very same lines. For a marker four columns wide or more (`"10. "`,
  or any bullet at the second nesting level) the quoted text landed four-plus spaces past the
  `>`, and the round trip read it back as an *indented code block inside the quote* rather
  than a paragraph. Only quotes that were not the item's first child were affected, because
  the first child renders with the indent state already cleared. The indent state is now
  suspended while the children render and applied once, by the quote, as it prefixes each
  line. Material for MkDocs admonitions render through the same helper and now carry the
  indent on their `!!!` header too, so a nested admonition no longer splits its header off at
  column zero.
- **Six table renderers no longer drop cells when a span collides.** `BaseRenderer._layout_table_grid`
  resolves declared `colspan`/`rowspan` values — which real documents routinely overstate — onto a
  grid, truncating a span rather than letting it overlap and widening the table rather than dropping
  a cell that no longer fits. Only the DOCX and PPTX renderers were migrated onto it; the
  reStructuredText, Org, LaTeX, ODT, ODP and PDF renderers each kept a copy-pasted fill loop that
  took the table's *width* from that layout but then placed cells at their *declared* spans, ending
  the row with `if col_idx >= num_cols: break`. Any cell pushed past the last column by an earlier
  row's `rowspan` was discarded with no warning: a two-row table whose second row declares
  `colspan=3` under a `rowspan=2` neighbour lost its final cell's content entirely in all six
  formats. All six now consume the shared grid's placements and emit the *effective* spans, so a
  collision costs a merge instead of content. Well-formed tables render byte-for-byte as before.
- **An email's attachment section is now built from AST nodes instead of Markdown spliced
  into the message body.** `process_email_attachments()` returned a Markdown string
  (`"\n\n## Attachments\n\n"` plus `![name](url)` lines) that was concatenated onto
  `message["content"]`. A plain-text body — the common case — is emitted as `Text` nodes,
  so the Markdown renderer escaped the whole thing: an email with one PNG attachment
  rendered `\## Attachments` and `!\[pic.png\]`, a broken heading and a dead image
  reference. The section is now a `Heading` plus a paragraph of `Image`/`Link` nodes, the
  same shape every other parser produces via `attachment_result_to_image_node`, so it
  survives into non-Markdown renderers too. Three golden snapshots that had recorded the
  escaped output were updated. Affected the `.eml`, `.mbox`/Maildir and `.msg` paths; on
  the latter two it was unconditional, since neither ever re-parsed the body as Markdown.

- **MBOX and Outlook bodies converted from HTML or RTF are no longer flattened into escaped
  plain text.** `parse_single_message()` reports `content_is_markdown=True` when it converts
  an HTML or RTF body to Markdown, and the EML parser has honoured that flag; the MBOX and
  Outlook parsers ignored it and split every body into `Paragraph(content=[Text(...)])`. The
  renderer then escaped the Markdown source, so a heading arrived as `\## Heading` and a link
  as `\[text\](url)`. RTF bodies are converted unconditionally — `convert_html_to_markdown`
  gates only the HTML branch — so Outlook-originated mail reaching the mbox or PST path was
  mangled under default options. All three parsers now share one `parse_email_body()` helper,
  and the PST branch sets the flag when it converts an HTML body. Structure loss also
  affected non-Markdown renderers, since headings and lists never became AST nodes at all.
- **An Outlook `.msg` file now reaches the Outlook parser instead of the RFC-822 email
  parser.** The `eml` converter claimed `.msg` in its extension list at a higher detection
  priority than the `outlook` converter, and extension matching runs before content
  sniffing — so any path or named stream ending in `.msg` routed to `EmlToAstConverter`.
  Neither converter defines a content detector, so nothing corrected the choice
  afterwards. The RFC-822 parser does not reject OLE/CFBF input: `message_from_binary_file`
  accepts the binary happily and yields a header-less message whose body is the compound
  file's bytes decoded as text, so `all2md mail.msg` produced mojibake rather than an
  error, and `extract-msg` was never invoked. The same bytes *without* a filename already
  detected correctly as `outlook` via magic bytes. `.msg` has been dropped from the `eml`
  extension list; its magic-byte patterns are all text mail headers and cannot match a
  compound file, so the eml parser loses no reachable input.
- **Format detection no longer reads a sentence as a filename.** `registry.detect_format`
  ran `os.path.splitext` over *any* `str` it was given, so a string holding document
  content was extension-matched on its tail: `to_markdown("Reminder: check results.csv")`
  detected `csv` and returned the one-cell table `| Reminder: check results.csv |`, and
  `to_markdown("Payload attached as invoice.pdf")` raised `FileNotFoundError` naming a path
  the caller never passed — the failure class [#233](https://github.com/thomas-villani/all2md/issues/233)
  fixed in the input loader, resurfacing one layer down because detection ran *before* the
  loader and derived its own answer. Detection now applies the loader's own
  `looks_like_path_attempt` rule, so the two agree: a `Path`, an openable `str`, and a
  path-shaped `str` (short, single-line, no whitespace, no `://`, ending in an extension
  all2md knows) all keep extension and MIME matching, and everything else is content. Path-ness
  is deliberately *not* gated on the file existing, since `detect_format` is also called on
  output paths that have not been written yet.
  Such a string is now also handed to the content detectors, which never saw it before —
  `content` stayed `None` for any `str` that was not an openable file. Inline string content
  therefore detects identically to the same content passed as `bytes`: HTML, JSON, XML and
  the rest are now recognised, and the structured-text detectors claim the same strings they
  already claimed on the `bytes` path (`"- a\n- b"` is YAML there and is YAML here). Where no
  detector matches, the fallback to `plaintext` is unchanged.
- **Writing to `out.txt` no longer silently strips every piece of formatting.** When no
  `target_format` was given, `convert()` inferred one from the output path — and
  `registry.detect_format` answers `"plaintext"` for anything it does not recognise,
  including a `.txt` extension and any unknown one. That answer is a *no-match* signal, but
  it was used as a renderer choice, so `convert("in.md", "out.txt")` rendered through the
  plaintext renderer: `# Title` became `Title`, `**bold**` became `bold`, and
  `[a link](https://example.com)` lost its URL entirely. The code had a guard for exactly
  this, comparing the inferred format against `"txt"` and substituting markdown, but
  `detect_format` has returned `"plaintext"` — never `"txt"` — since it was rewritten, so
  the guard had been dead the whole time and the documented "defaults to markdown"
  behaviour never fired. All three sites (`convert()`, and the CLI's merge and
  single-file conversion paths) now compare against `"plaintext"`. Only *inference* is
  remapped: an explicit `target_format="plaintext"` or `--to plaintext` still selects the
  plaintext renderer, and a recognised extension such as `.html` or `.docx` is still
  honoured.
- **PPTX run hyperlinks are no longer discarded.** `_process_paragraph_runs_to_inline` built
  a `Link` node for every hyperlinked run into a local `result` list, but both of the
  function's exit paths returned `inline_nodes` (the output of `group_and_format_runs`,
  which never captures hyperlinks) instead — the hyperlink loop was dead code, so every
  PPTX hyperlink's URL was silently dropped and only the anchor text survived. Runs are now
  split into consecutive stretches by hyperlink address; each stretch is formatted
  independently (so bold/italic inside a link's text still applies) and hyperlinked
  stretches are wrapped in a `Link` node, preserving run order relative to surrounding plain
  text.
- **PPTX grouped shapes no longer drop all of their contents.** `_process_shape_to_ast`
  handled text frames, tables, images, and charts and then fell through to `None` for
  everything else. A `GroupShape` has none of those attributes itself — its content lives
  entirely in its member shapes — so slides with a grouped diagram, SmartArt-converted
  shapes, or manually grouped callouts (all extremely common in real decks) lost that
  content with no warning and no degraded-content signal. The parser now recurses into
  `shape.shapes` for any `GroupShape`, in document order, and handles groups nested inside
  groups.
- **A PDF figure caption is now taken from the layout model's `caption` region**, not
  guessed from a fixed band of text near the image. The old rule matched a figure cue
  (`Figure 3`) against a 50pt band above and below the image and, failing that, accepted
  *any* text under 200 characters beginning with a capital letter — which on a journal page
  is a running head, an author list, or an ordinary sentence. Scored against JATS figure
  captions over 12 PMC articles, it returned 32 strings of which 19 were captions (59%
  precision, 50% recall). Reading the `caption` regions the layout model already predicts
  and binding the nearest one below the figure — below rather than above, which is the
  convention for figures and the opposite of a table's — returns 31 strings of which 27 are
  captions (87% precision, 74% recall). Where `pymupdf-layout` is not installed the cue
  match still applies but the catch-all fallback is gone, which trades 6 points of recall
  for 20 of precision (79%/44%). Requiring a cue *on top of* a layout region was measured
  and rejected: 0.9 points of precision for 8.8 of recall, because real captions do not all
  open with the word "Figure". No output changes yet — the detector's result still reaches
  nothing, and routing it into `Image.caption` is the next step.
  ([#338](https://github.com/thomas-villani/all2md/issues/338))
- **An image next to a blank line is no longer silently dropped from a PDF.** The caption
  detector checked a text band for content *before* stripping it, so a band holding only
  whitespace became an empty string and then raised `IndexError` on `text[0]`. Image
  extraction wraps each image in `except Exception: continue`, so the crash never surfaced
  as an error — it discarded the whole image, after it had been successfully decoded and
  encoded. Measured at 1 image in 70 across 20 PMC articles, in `save` and `base64` modes
  with `include_image_captions` left at its default of `True`.
  ([#338](https://github.com/thomas-villani/all2md/issues/338))
- **A nonexistent `Path` input no longer raises a misleading "Unsupported input type."**
  `LocalPathRetriever.can_handle()` returned `False` for a `Path` that does not exist, and no
  other retriever accepts a `Path`, so the loader fell through to a generic "Unsupported input
  type: WindowsPath" `ValidationError` instead of the accurate, path-naming error `load()`
  already raised but could never reach. `can_handle()` now accepts any `Path` instance,
  letting `load()`'s existence and file-vs-directory checks run and surface their message —
  "Path does not exist: ..." — instead.
- **An AsciiDoc hard line break inside a table cell no longer splits the row.**
  `AsciiDocRenderer.visit_line_break` emitted `' +\n'` for every hard break regardless of
  context, and a table row is written as one source line, so a cell with an embedded hard
  break carried a literal newline into the middle of it. The project's own `AsciiDocParser`
  reads rows line by line: re-parsing `'line1 +\nline2 |b'` produced a one-cell row
  (`'line1 +'`) followed by a spurious second row (`'line2'`, `'b'`) instead of the original
  two-cell row, and the `' +'` marker leaked into the first cell's text. The renderer now
  tracks whether it is inside a table cell and, in that context, renders a hard break the
  same way it already renders a soft one — as a single space — since AsciiDoc has no
  in-cell line-break idiom this project's parser reads back as anything other than a new row.
- **Text after a MediaWiki list or `:` block quote is no longer silently dropped.**
  mwparserfromhell lumps everything up to the next markup construct into a single Text
  node, so the paragraphs that follow `* item\n* item\nSome text.` lived inside the last
  list item's Text node — the parser truncated that node to its first line for the item
  and discarded the rest, along with the trailing paragraphs. The list/quote parsers now
  return the unconsumed remainder so the caller can run it back through normal paragraph
  processing; a list or quote whose Text node ends exactly at the last marker line still
  emits no stray paragraphs.
- **MediaWiki inline formatting no longer fuses with the words around it.**
  mwparserfromhell splits a paragraph into one Text node per inline-markup boundary, so
  `"This is '''bold''' text."` parsed to `Text('This is'), Strong([Text('bold')]),
  Text('text.')` — every fragment fully stripped of its separating space — and rendered as
  `This is**bold**text.`. Text fragments now collapse internal whitespace runs to a single
  space instead of stripping them away, keeping the one space that separates a fragment
  from a neighbouring `Strong`/`Emphasis`/`Link` node; only the true edges of a paragraph
  or heading (trimmed once, when the fragment buffer is flushed) are stripped, so trailing
  newlines and leading blank lines still produce clean paragraph/heading text with no stray
  edge whitespace.
- **The PDF image-caption fallback no longer treats a plural sentence opener as a figure
  cue.** The fallback (used when the layout model has no `caption` region for an image)
  matches a line against a "Figure 3" / "Fig. 2b"-style opener, but the pattern allowed zero
  whitespace before its letter alternative and matched the whole thing case-insensitively —
  so `[A-Z]` also matched the lowercase trailing "s" of a plural: "Figures in this study",
  "Images were acquired using a confocal microscope" and "Tables 1 and 2" all satisfied the
  cue as if the "s" were a figure-letter locator like "Fig B". The locator half of the match
  (the digits or letter after the keyword) is now checked case-sensitively and, for a letter,
  requires real whitespace before it, so a plural opener's trailing "s" can no longer stand in
  for one. Genuine cues ("Figure 3:", "FIGURE 4", "Fig B", "Table 1.") are unaffected.
- **`header_min_occurrences` now actually filters by occurrence.** The option is documented
  as "minimum occurrences of a font size to consider it for headers" (its docstring's stale
  "default 3" is also corrected to the real default, 5), but the statistic it was checked
  against accumulated *characters*, not occurrences: `fontsizes[size] += len(text)` per span.
  A font size needed fewer than 5 rendered characters — trivial for almost any span — to be
  dropped, so the filter was a near no-op regardless of how many times that size actually
  appeared. A separate line-occurrence count is now tracked and checked against
  `header_min_occurrences` instead. Body-text detection ("which size covers most of the
  page") still runs on the character-count statistic, unaffected by this change, since
  characters and occurrences answer different questions and a paragraph condensed onto one
  packed line should still out-rank a heading for body status. The single largest font size
  on the page is exempt from the occurrence check: by convention it is the document's title,
  which renders once by design and would otherwise never clear a repetition threshold now
  that repetition is measured for real. Every other size — subordinate headings, and any
  one-off oversized span the filter exists to catch — is filtered as documented. This is a
  real behaviour change for header detection: a font size that previously qualified on
  character count alone but occurs only a couple of times (and is not the page's largest)
  will no longer be treated as a heading size.
- **WebArchive subresource extraction no longer silently drops files on Windows.**
  `_extract_subresources` had two defects, both masked by the method's blanket
  `except Exception: logger.warning(...)`. A text subresource (a plist `<string>`, not
  `<data>`) was written with `Path.write_text()` and no explicit encoding, so on Windows —
  where the platform default is cp1252 — any non-Latin content raised `UnicodeEncodeError`
  and the resource was dropped; it's now written as UTF-8. Separately, the filename was
  taken as `Path(resource_url).name`, which keeps a URL's query string (`img.png?v=1`); `?`
  is illegal in a Windows filename, so the write raised `OSError` and the resource was
  dropped. The filename is now taken from the URL's path only (query string and fragment
  stripped) and run through the existing attachment-filename sanitizer.
- **A detected PDF figure caption now reaches `Image.caption` instead of being
  discarded.** The caption was routed through `fallback_alt_text`, a dead path:
  extraction writes a non-empty placeholder alt text (`Image from page N`), so
  the fallback never fired and `include_image_captions=True` could not affect
  output in any attachment mode. The caption now rides on the node's `caption`
  field — visible page content set beside the figure, not a substitute for it —
  and the Markdown renderer already round-trips it as an italic line plus a
  marker comment. The default `alt_text` mode still extracts nothing; that is
  the remaining half of the defect and is tracked separately.
  ([#340](https://github.com/thomas-villani/all2md/issues/340))
- **DokuWiki footnote definitions no longer fuse their paragraphs into one token.**
  A multi-paragraph definition was rendered through the inline path with nothing
  between the blocks, so `first para` and `second para` came out `first parasecond
  para` -- a destroyed word boundary, the same corruption class fixed for reST and
  Org definition lists ([#347](https://github.com/thomas-villani/all2md/issues/347)).
  Blocks now render separately and join with a space. The paragraph boundary itself
  is still lost -- DokuWiki's inline footnotes have nowhere to carry it -- and the
  round-trip fuzzing gate continues to document that; the words survive.
- **Org footnote definitions keep their paragraphs across a round trip.**
  Org continues a footnote definition across a single blank line and ends it at
  two, but neither side spoke that dialect
  ([#347](https://github.com/thomas-villani/all2md/issues/347)): the renderer
  joined a definition's paragraphs with a bare newline (one continuation line on
  re-parse) and followed a definition with a single blank line (which would
  swallow the next block), while the parser's block splitter discarded the blank
  counts entirely. The renderer now separates a definition's paragraphs with one
  blank line and follows a definition with two; the splitter counts the blank
  lines between blocks, and single-gap paragraph blocks after a `[fn:id]` join
  its definition. Also ported the boundary-break hoisting cure
  ([#391](https://github.com/thomas-villani/all2md/issues/391)) to the Org
  span delimiters (`/`, `*`, `+`, `_`): a hard break at a span's edge stranded
  the delimiter at a line start, where `* ` opens a headline and `+ ` a list
  item.
- **reST footnotes survive a round trip with their identifiers and paragraphs.**
  Three defects stacked ([#347](https://github.com/thomas-villani/all2md/issues/347)):
  the renderer spelled every footnote `[a1]_` / `.. [a1]`, which for an
  alphanumeric label is reST *citation* syntax, so the footnote stopped being
  one -- non-numeric identifiers now use the named auto-numbered form
  (`[#a1]_` / `.. [#a1]`), with escaped whitespace (`word\ [#a1]_`) where a
  marker rides a word, since docutils only starts inline markup after a
  boundary. A multi-paragraph definition rendered as continuation lines and
  read back as one paragraph -- its blocks now separate with blank lines at
  the marker's body column, and hard breaks inside a body fall back to raw
  newlines so `| ` line-block syntax cannot displace it. And the parser
  preferred docutils' normalized anchors (`ids`, e.g. `footnote-1`) over the
  label as written (`names`), mangling identifiers even for plain numbered
  footnotes; it now takes the name on both definitions and resolved
  references, and resolves docutils' internal `\x00` escape markers instead
  of copying them into text.
- **reST and Org definition descriptions no longer fuse or lose words.** Both
  renderers concatenated a description's paragraphs with nothing at all between them,
  so `alpha` and `beta` came back as the single token `alphabeta` -- a destroyed word
  boundary, not a lost break ([#352](https://github.com/thomas-villani/all2md/issues/352)).
  The reST renderer now separates blocks with a blank line at the same indent, which
  round-trips the paragraph count exactly; the Org renderer joins blocks as indented
  continuation lines, so the boundary degrades to a line rather than a fused word.
  Worse than the reported fusion, the Org *parser* silently deleted every definition
  line that did not start a new `- term ::` item -- a wrapped definition lost all but
  its first line; continuation lines now join the open definition. A term's several
  descriptions still flatten into the one definition each syntax can hold (docutils:
  one definition per term; Org: one `::` per item) -- words intact, count inherently
  lost -- and the fuzzing-gate entries now say exactly that.
- **PDF: a subsection heading printed directly under its section heading is no
  longer fused into it.** The wrap-merge that reassembles a long title set on
  two printed lines had no width test, so `Methods` over `Study design` became
  one heading — and both section titles went missing, the largest single class
  (~30%) of the heading residual on the PMC born-digital corpus
  ([#400](https://github.com/thomas-villani/all2md/issues/400)). A line only
  wraps because it filled its measure, so the merge now requires the first line
  to fill at least `HEADING_WRAP_MIN_FILL` (0.8) of the two lines' shared
  width — a threshold read off 307 labeled merges: true wraps fill 0.852–1.0,
  the separable fused band 0.22–0.84. Pairs whose first line is the wider one
  (`Methods and Design` over `Study design`) remain geometrically inseparable
  and still merge; that residual is documented on the issue.
- **The AsciiDoc renderer/parser pair stops rejecting, corrupting, or leaking its own
  output.** Four defects, one format. A bold or italic span wrapping only a hard break
  stranded its delimiters at a line start, where `* ` is a level-1 list marker and
  `** ` a level-2 one -- the first silently turned emphasis into a list item, the
  second crashed the parser outright, the round-trip matrix's only open crash
  ([#353](https://github.com/thomas-villani/all2md/issues/353)); boundary breaks now
  hoist outside the delimiters, the same cure as markdown's #391. A definition-list
  description on the line directly below its `term::` -- the standard placement, and
  what this renderer itself emits -- parsed to nothing: the term came back empty, the
  text as a sibling paragraph, and the list split at every term
  ([#351](https://github.com/thomas-villani/all2md/issues/351)); unindented lines
  adjacent to the term now bind to it as one wrapped paragraph. The renderer also
  fused a description's paragraphs into one token (`only`+`extra` -> `onlyextra`,
  #352's class); blocks now join as continuation lines. And the parser did not
  recognise the named inline footnote form `footnote:a1[text]` -- valid Asciidoctor
  and the renderer's own spelling -- so the raw markup leaked into the prose as
  literal text ([#346](https://github.com/thomas-villani/all2md/issues/346)); it now
  parses, a hard break inside the macro's brackets degrades to a space instead of an
  unparseable embedded newline, and an id referenced but never defined gets an empty
  definition rather than an unbalanced round trip.
- **The Markdown renderer no longer emits markdown its own parser misreads.** Three
  defects shared that shape. A spanned table was written one pipe cell per AST cell
  while the delimiter row was sized to the logical width, so a `colspan` header made
  the cell counts mismatch and GFM read the whole table as prose; cells are now placed
  on the resolved grid, spans padded with empty cells -- the merge is lost (pipe tables
  cannot express one), the table is not, and rows after a `rowspan` stay in their own
  columns instead of sliding left ([#385](https://github.com/thomas-villani/all2md/issues/385)).
  A hard line break was always spelled as two trailing spaces, so a break on a line
  with no visible text (one break following another) left a whitespace-only line, which
  is a paragraph boundary in every conformant parser -- consecutive breaks silently split
  their paragraph in half; such breaks now use the backslash spelling, which puts a
  visible character on the line ([#384](https://github.com/thomas-villani/all2md/issues/384)).
  And an emphasis, strong, or strikethrough span wrapping nothing visible -- or ending in
  a line break -- stranded its delimiter run alone at a line start, where `***` is a
  thematic break and `~~~~` opens a tilde code fence that swallows the rest of the
  document; nested strikethrough now renders its inner content bare (GFM strikethrough
  does not nest), spans over nothing visible emit no delimiters, and boundary breaks are
  hoisted outside the delimiters ([#391](https://github.com/thomas-villani/all2md/issues/391)).
  The round-trip fuzzer's figure-gate strategies were constrained to avoid the first two
  defects and its footnote allowlist carried the third under a wrong attribution; the
  constraints and the stale allowlist entry are removed, so the gates now guard all
  three classes.
- **The PMC born-digital lane runs again.** Moving the corpus fetchers' XML parsing to
  `defusedxml` left the scheduled `PMC Born-Digital Fidelity` workflow crashing at import:
  it syncs a deliberately lean environment (`--extra pdf_layout --extra ocr`), and
  `defusedxml` lived only in format extras the lane does not install, so the 2026-08-15
  scheduled run died in 29 seconds before scoring a page. A run that cannot execute also
  cannot count toward the lane's exit criterion (two consecutive clean scheduled runs
  before a fidelity baseline is recorded), so this was holding the gate open. What the
  benchmark lanes import beyond the library now has its own named home — a `benchmarks`
  extra — instead of borrowing from a format extra that happened to carry it.
- **reST line blocks are no longer silently dropped.** A `| ` line block fell
  through the parser's unknown-node branch, so every line of it vanished from
  the output -- text loss, not formatting loss. A line block now parses as a
  paragraph whose lines join with hard breaks; nested (indented) lines flatten
  into the same paragraph, since the AST does not model their indentation.

### Changed

- **An HTML `<figcaption>` no longer overwrites the image's alt text** under
  `figures_parsing="image_with_caption"`. It binds to `Image.caption`, so a figure that
  carries both a real `alt` attribute and a caption keeps both. Previously the caption was
  only absorbed when the image had no meaningful alt text of its own, and absorbing it
  destroyed the alt text when it did. A caption with no image to bind to is still emitted as
  its own paragraph rather than dropped.
- **The born-digital lane records *why* a table region was rejected, and how many were**
  (payload schema 4). The parser distinguishes nine reasons for rejecting a table region and
  coalesces repeats of `(parser, kind, detail, severity)` while summing their counts. The
  lane read back only `kind`, and then counted coalesced *event objects* — so an article
  rejecting twelve regions and one rejecting a single region contributed identically, and
  `table_rejected: 101` was neither a count of regions nor of articles but of event objects,
  which is the least meaningful of the three. Nothing downstream could tell a corpus-wide
  detection failure from one pathological document, and nothing could tell an improvement
  from a regression, because some of those reasons are the parser *correctly* refusing to
  grid a page of prose.
  `degraded_events` now reports occurrences broken down by reason, with the number of
  articles each reached beside it — the two answer different questions and diverge sharply
  here, since a single article contributed twelve of the twenty-nine
  `text_grid_splits_words` rejections measured across twelve articles. This is a benchmark
  payload change only; no conversion behaviour changes, and no published figure moves.

### Fixed

- **A list item's text may run onto the lines below it** (AsciiDoc). AsciiDoc wraps freely:
  the lines after `* item` are part of that item until a blank line, another item, or a
  block. The parser never implemented this. Where it was merely lossy, the run-on line
  surfaced as a sibling paragraph *after* the list instead of as the item's own text; where
  it was worse, the stray line ended the list, so a nested item on the next line had no
  level-1 parent and the conversion failed outright with
  `ValueError: Cannot nest to level 2 without a parent item at level 1`. Three lines of
  ordinary hand-written AsciiDoc — `* a`, `b`, `** c` — were enough to hit it. The joining
  rule, hard breaks and all, already existed for paragraphs and is now shared with list
  items rather than duplicated, and it merges the text nodes a wrap leaves adjacent, so
  `* a` / `b` and `* a b` now parse to equal documents. Found by the generative round-trip
  gates on their first per-PR run. ([#343](https://github.com/thomas-villani/all2md/issues/343))

- **One rejected table region is no longer counted as two** (PDF). When the layout model
  predicts a table region and a grid is found there but then refused, the refusing guard
  records its own specific reason — `text_grid_splits_words`, `degenerate_grid`,
  `mostly_empty`. The method that owns this already carried a note forbidding the vaguer
  `layout_region_not_tabular` from being added on top, because that counts the same region
  twice and takes a second bite out of the confidence score. The flag the note relies on did
  not work for the case it was written for: `found_grid` was set *after* the split-word
  guard, and that guard `continue`s, so the flag was only ever true for grids that
  *survived* — never for a grid found and then rejected.
  The signature is unmistakable on the born-digital corpus. Across 12 articles the two
  reasons appear in exact 1:1 correspondence in every affected article — 1/1, 4/4, 6/6,
  12/12, 29 each in total — which is one region counted twice rather than two regions
  rejected. So the confidence score was penalised twice for a single refusal, and the
  benchmark's headline `table_rejected` count roughly doubles its dominant case, which
  matters because that number is read as "tables we threw away". The flag is now set when a
  grid is *found*, which is what its name and the note both already said it meant.
  The existing regression test asserted this property but only on the arm that satisfied it:
  it drives `lines_strict` with a degenerate grid, reaching the foot of the method with the
  flag already set. The new one drives the text-alignment arm where the defect lived, and
  asserts the recorded *reasons* rather than the counter — a counter cannot see one region
  rejected under two names.
- **The PMC born-digital corpus is back to 66 articles.** `PMC11000011.1` was withdrawn
  upstream (#329), and since #330 the lane degraded gracefully and scored 65 of 66. That is
  the right behaviour for an incident and the wrong steady state: a permanently-false
  `complete_corpus` is a permanently-yellow test, so the *second* withdrawal would be
  invisible against a run that already looks like that — and it quietly consumes the
  tolerance budget that exists for real incidents, which aborts the load past a tenth of the
  selection.
  The replacement is drawn by the selection process rather than chosen: only the
  `PMC11000000` seed was re-walked, through the same `build_manifest` entry point with the
  committed stride, `per_seed`, candidate cap and filter, because a hand-picked article would
  bias the corpus in a way nothing downstream could detect. The walk also shows the
  withdrawal is a rejection rather than an outage — the prefix still lists and only the PDF
  404s — so stride alignment is preserved and the seed's two surviving members re-select
  byte-for-byte identically. Only the third slot moves, to `PMC11000033.1`. The pin moves
  `34cc7c50` → `9ba5c0cd`, so the next run uses a new digest-keyed cache directory.
  Re-recorded `benchmarks/pmc/reference.json` against the new pin on CI, and updated every
  figure in `docs/source/benchmarks.rst` in the same change. The headline readings barely
  move, which is what a representative corpus should do when one article of 66 is swapped:
  recall of attainable text 95.3%, novel n-grams 1.0%, both unchanged to the published
  precision. Tables go from 88-against-117 to 92-against-121 (#332).
- **The published fidelity figures are now checked against the artifacts they come from.**
  `docs/source/benchmarks.rst` is the one place the project makes a public quality claim, and
  the claim rests entirely on each number coming from a committed artifact — but nothing
  enforced the correspondence. The page and the artifacts were written in the same change and
  agreed on the day; the first time a pin moved they could silently stop agreeing, and a
  stale figure on that page reads exactly like a measured one. This lane had already
  published a comparison between two runs covering different corpora, so the failure mode is
  demonstrated rather than theoretical.
  The check is built the strong way round: rather than scraping numbers out of the prose and
  asking whether each looks plausible — which cannot see a figure that should be there and is
  not, and needs an exemption for every incidental integer — each published claim is declared
  as a snippet rendered *from* the artifact, and the page must contain it verbatim. Matching
  the whole line rather than the number alone means a stale line fails too. Verified the
  judge can fail: against the pre-update page it reports exactly the nine figures that
  moved, while the unchanged OmniDocBench readings still match.
  Two stronger invariants ride along, because matching rendered text still assumes the
  artifact itself describes the right corpus. `reference.json`'s `corpus_pin` must equal the
  SHA-256 of the committed `manifest.json`, so a manifest edit landing without a re-record —
  precisely what #332 had to repair — fails immediately rather than at the next scheduled run;
  and the published reference must be a *complete* run covering every article the manifest
  names, since `complete_corpus` going false is the right signal for a run and the wrong state
  for the artifact a public page quotes as its reading.
- **Three AST walkers stopped dead at List and Table nodes.**
  `AddAttachmentFootnotesTransform._collect_footnote_refs`,
  `GenerateTocTransform._collect_headings`, and `GenerateTocTransform._inject_heading_ids`
  recursed only through `hasattr(node, "children")` / `hasattr(node, "content")`, but `List`
  stores its items in `.items`, `Table` in `.header`/`.rows`, `TableRow` in `.cells`, and
  `DefinitionList` in `.items` tuples — none of which the check saw, so recursion silently
  stopped the moment it reached one of those nodes. In practice, the CLI's
  `add-attachment-footnotes` transform never emitted a `FootnoteDefinition` for an
  empty-URL `Image`/`Link` nested in a list or table cell, and `GenerateTocTransform`
  (Python-API-only) omitted headings nested the same way from the generated TOC and never
  injected their ids. All three walkers now recurse via the shared `get_node_children()`
  helper (`src/all2md/ast/nodes.py`) that every other AST walker in this codebase already
  uses, so they see every node type uniformly. `_inject_heading_ids` also had to gain
  a hand-rolled `DefinitionList` case, since `replace_node_children()` deliberately refuses
  to rebuild that node's `(term, [descriptions])` tuple structure generically.
- **HTML: bare text directly under `<body>` (or in a body-less fragment) is no longer
  discarded.** The top-level walk only processed `Tag` children of `<body>`/root and skipped
  every `NavigableString`, so `<body>Loose text. <p>Paragraph.</p>Trailing text.</body>` kept
  only the `<p>`, and a pure fragment like `Just plain text with <b>bold</b> inside` parsed to
  a `Document` containing just `Strong('bold')` with all the surrounding plain text deleted.
  The rest of the parser already had a mechanism for this — `_process_block_container`
  accumulates adjacent inline content and flushes it into a single `Paragraph` when a block
  sibling is reached — so the top-level walk now delegates to it instead of duplicating a
  narrower, buggy version of the same logic. Whitespace-only text between block elements
  still produces no paragraph.
- **XLSX cell hyperlinks render as real links again, instead of escaped literal text.** The
  parser built a markdown-syntax string (`[text](url)`) for a hyperlinked cell and handed it to
  `build_table_ast()` as plain cell text, which wrapped it in a `Text` node — so every renderer
  saw an ordinary string, not a link. The Markdown renderer escapes brackets in `Text` content,
  so a hyperlinked cell rendered as `\[text\](http://x)` instead of a working link, and the HTML
  renderer emitted the literal bracket syntax instead of an `<a>` tag. The parser now extracts
  each cell's (text, hyperlink URL) pair and, for a hyperlinked cell, builds a real `Link` node
  directly in the `TableCell` — the same thing the DOCX, PPTX and HTML parsers already do.
  `build_table_ast()` (shared by CSV, ODS and XLSX) gained a second accepted cell shape for
  this: a cell can still be a plain string, unchanged for every other caller, or a pre-built
  `list[Node]` used as-is. ODS has no cell-hyperlink extraction at all yet, so it is unaffected
  and left as-is.

## [1.12.0] - 2026-08-12

### Added

- **A conversion fidelity page** (`docs/source/benchmarks.rst`), with a committed evidence
  artifact behind it (`benchmarks/pmc/reference.json`). The benchmark lanes have been
  producing numbers for several releases and none of them were published anywhere a user
  would look: the documentation could say all2md converts documents well, but not how anyone
  would check. Every figure on the page now comes from a committed artifact and is printed
  beside its control — the same measurement applied where it ought to fail — because on most
  text metrics the highest-scoring converter is one that dumps the raw text layer with no
  structure at all, and a fidelity score with nothing to falsify it is not evidence.
  The born-digital reading, over 65 articles and 699 pages of publisher PDFs scored against
  publisher JATS: **95.3%** of attainable text recovered against a 0.4% wrong-article
  control, and **1.0%** of emitted n-grams novel — containing a word the document does not
  have anywhere — against a 0.7% control. Both figures are reported with the denominators
  that make them readable rather than flattering, and the page explains why raw recall
  (60.1%) and raw unsupported output (6.2%) are the wrong numbers to quote.
  It is candid where the numbers are weak. Tables are the worst area and say so: 88 emitted
  against 117 expected, with detection rather than extraction as the bottleneck. It also
  states what the lanes structurally cannot see — every corpus is English, so a change that
  deleted all CJK, Cyrillic and Arabic text would score perfectly on all three.
- **Content precision beside content recall on the born-digital lane**
  (`benchmarks.pmc.article.measure_precision`). Recall alone cannot be trusted, and this lane
  has already been misread once because of it: the highest recall available on this corpus
  comes from emitting the raw text layer with no structure whatsoever, so recall rising is not
  by itself good news. The new instrument asks the converse — does the output contain anything
  the document does not — against the PDF's own text layer rather than JATS, because JATS is
  not what the page prints and scoring against it would charge the parser for reproducing the
  document faithfully.
  Raw precision turned out to need a denominator of its own, for the same reason raw recall
  needed its attainable ceiling. Most of what a *correct* conversion emits unsupported is the
  document's own words in an adjacency the text layer does not have: all2md orders columns and
  joins blocks, the layer comes out in PyMuPDF's order, and every disagreement mints n-grams at
  the seam. Measured over five articles that is **4.8%** of emitted n-grams, against **0.5%**
  carrying a word the layer never has anywhere — so reporting the raw figure would have made
  the result nine times worse than the parser deserves. The two are reported separately, and
  `novel_share` is the figure to read.
  Duplication is counted apart from both, because a block emitted twice is an unchanged set and
  a doubled multiset — no set-based score can see it. Both figures ship with the
  mismatched-article control the lane already applies to recall.
- **A PDF conversion guide** (`docs/source/pdf.rst`). PDF is the format all2md works hardest
  at and the one with no dedicated page: the deepest hand-written coverage was five bullets in
  the overview that predated layout analysis entirely, and of the twelve OCR flags, nine
  appeared only in the generated option reference — listed, never explained. The new page
  starts from what a PDF actually is (positioned glyphs, so every heading, table and reading
  order is inferred) and then covers the two per-page routes through a document, layout
  analysis and why `pdf_layout` is excluded from `all`, the table strategies and the
  whole-word guard on the borderless fallback, column ordering, the heading/list/dehyphenation
  rules that explain otherwise-arbitrary output, and when `auto` OCR fires — including that
  `image_area_threshold` changed meaning as well as default this release. It records the
  trade-offs as measured numbers rather than claims, and it is candid about the limits, such
  as list items the PDF prints with no marker at all, which no marker rule can recover. The
  overview and format pages now link to it instead of restating a stale summary.
- **Every registered format's options class is now importable from both `all2md` and
  `all2md.options`.** Twenty were missing from `all2md.options` and thirty-one from the top
  level, including whole formats — `ArchiveOptions`, `EnexOptions`, `MboxOptions`,
  `OutlookOptions`, `WebArchiveOptions`, and the JSON, YAML, TOML, INI, Textile, OpenAPI and
  BBCode option classes — so configuring those converters from the Python API meant importing
  from a private submodule path. The split did not track anything: `ArxivPackagerOptions` was
  reachable from `all2md` but not from `all2md.options`, which is backwards from every
  sibling. The two surfaces are now derived from the converter registry and a test fails if
  either drifts from it again, so adding a format cannot quietly skip the export (#184).
- **`OCROptions` and `MetadataRenderPolicy` are importable from `all2md` and `all2md.options`
  too.** Both are the declared type of a field on an exported options class — `PdfOptions.ocr`
  and `BaseRendererOptions.metadata_policy`, the latter reaching every renderer — so a caller
  has to construct one to set that field, and neither was reachable from either public
  surface. Configuring OCR from the Python API meant importing `all2md.options.common`, which
  the `PdfOptions` docstring told you to do; passing a plain dict instead did not work, and
  failed deep inside parsing with `'dict' object has no attribute 'enabled'` rather than at
  the call. The check that was supposed to catch this could not: #184 derives its expectation
  from the converter manifest, which names only *format* options classes, and a nested
  configuration group belongs to no format. The new rule is derived rather than listed — any
  dataclass appearing in a public options class's field annotations must be public itself —
  and it resolves the annotations before looking, because this package uses `from __future__
  import annotations` and 91% of those fields carry their type as a plain string, so the
  obvious version of the check inspects 89 of 982 fields and reports success.
- **`layout_feature_set`, choosing which layout classifier reads the page** (`--pdf-layout-feature-set`,
  requires `pymupdf-layout`; inert otherwise). The package bundles three: `imf+rf` (the
  default, image and text-geometry features), `imf` (image only) and `rf` (text geometry
  only). Which one is right depends on the document, so it is now a searchable option and
  is registered as an `optimize` knob rather than decided globally. The difference is not
  subtle: on a two-column reference page the image-feature models read the dense left column
  as a table — deleting nine reference entries before the fix elsewhere in this release, and
  splitting one table into two on three further pages — while `rf` labels all 41 entries
  correctly and predicts no table at all. Across 20 born-digital articles `rf` led on every
  axis measured (title recall 0.9916 → 0.9972, identical table content recall, three fewer
  spurious table nodes on the same 16 pages, 29% faster for skipping image inference).
  **The default is deliberately unchanged**: that is one corpus of one document kind, and
  image features plausibly earn their place on scanned pages, of which it contains none.
  Models are now cached per feature set instead of in a single global — an unkeyed cache
  returned whichever model loaded first, which would have made every arm of a search over
  this knob identical and the setting look inert.
- **A pinned PMC Open Access corpus for born-digital PDF benchmarking**
  (`benchmarks/pmc`). The existing external ground-truth lane is 981 rasters, so it
  measures the OCR path; nothing external covered text-layer extraction, vector table
  detection or layout-derived reading order, which is most real-world PDF conversion.
  Articles come from the `pmc-oa-opendata` bucket, where each versioned prefix holds the
  publisher PDF beside its JATS XML — publisher-produced ground truth with real sections,
  paragraphs and table cell markup. The bucket has no corpus-wide revision to pin against,
  so a committed manifest of SHA-256 digests for both files of all 66 articles takes that
  role: loading never lists the bucket, revalidates every byte, and keys its cache by the
  manifest digest. Selection keeps an article when its JATS has at least one `<p>` and its
  PDF carries vector drawings; every rejected candidate is recorded by reason. Corpus
  bytes are not committed, and this ships no oracle or gate — those follow separately.
  A `characterize` command measures what the built corpus actually contains, deliberately
  independent of the filter that selected it: 750 pages, 100% with a text layer, 81.1%
  with vector drawings, **0% with the single-full-page-image scan shape** — the inverse of
  the raster lane, and the zero was checked against a known scan first to confirm the test
  can fire at all. An `align` command measures whether article-level JATS truth can be
  projected onto PDF pages: **95.7% of blocks place onto a page or an identifiable
  adjacent pair**, with a 1.9% miss rate. Placement is content-only, never using extracted
  reading order, so it cannot quietly grade the reading-order metric against itself — and
  it ships with a control that scores every block against a different article's pages,
  where the false-placement rate is 0.8%.
- **A born-digital scoring lane over that corpus** (`benchmarks.pmc score`). Each article is
  converted once and every page scored against the JATS truth projected onto it, through the
  *same* oracle the raster lane uses, so a number here means what a number there means. Page
  boundaries come from the parser's own per-page separators, which keeps cross-page context
  intact — splitting the PDF into single-page files would hide exactly the defects this lane
  exists to find — and a dropped page raises rather than silently shifting every later page's
  ground truth. Blocks that will not resolve to a page are excluded **and reported** as an
  error budget printed with every run. Three controls ship inside the run: each page is
  scored again against the *next page of the same article*, against deliberately reversed,
  scrambled and halved output, and with OCR left enabled in auto mode so "no page needed OCR"
  stays a measurement that could fail rather than a configuration. Two dimensions are
  reported but flagged unusable as gates, with the measurement that disqualified them —
  `block_structure_similarity` separates own-page from wrong-page output by only ~0.06 and
  *rises* when half the content is deleted. Whole-article content recall ships with its
  attainable ceiling: only 61.1% of JATS blocks are recoverable from the PDF text layer by
  any parser, because structured citations and bylines record words in an order the page
  never prints, so raw recall on its own reads as parser loss that is not there.

### Changed

- **Raw HTML in Markdown is passed through instead of escaped.** The Markdown renderer's
  `html_passthrough_mode` now defaults to `pass-through`. Escaping was described as a
  security posture, but it was not the one doing the work: in the `html → markdown`
  direction — the direction where untrusted input actually arrives — the HTML *parser* maps
  tags to AST nodes and drops `<script>`, `<iframe>`, `<form>`, `<object>`, `<embed>` and
  `<svg onload>` outright, so they never reach a renderer to be escaped. The `HTMLBlock` and
  `HTMLInline` nodes the Markdown renderer actually saw came from the Markdown *parser*:
  HTML an author wrote in their own Markdown, which Markdown permits by design and which
  any downstream renderer would have rendered from the original file anyway. Escaping it
  broke `markdown → markdown` for no gain — our own `README.md` lost the contents of all
  eleven `<details>` sections and scored 97; it now scores 100 with no deltas, as do all six
  tracked root documents, and the CI fidelity gate is re-recorded from 97 to 100. Converting
  *untrusted* Markdown is the case that wants the old behaviour: pass
  `html_passthrough_mode="escape"` (or `--markdown-html-passthrough-mode escape`). Only the
  Markdown renderer changes; the HTML, AsciiDoc and Textile renderers still default to
  `escape` (#178).
- **PyMuPDF is imported under its own name, not the deprecated `fitz` alias.** Some PyMuPDF
  releases emit a `DeprecationWarning` on `import fitz`, which reached anyone running the
  CLI as noise about a dependency they did not choose and could not act on. `pymupdf` has
  been the real module name since 1.24.3 and we require 1.27.2, so nothing is lost: 149
  references across 15 modules now use it. No public API changes — the `fitz` module object
  is still what PyMuPDF hands back, and `_pdf_layout.py` still neutralises the layout hook
  on both module objects, since the alias can be a distinct object in some installs (#284).
- **`AttachmentOptionsMixin` and `CloneFrozenMixin` are no longer part of the public API.**
  They remain importable from `all2md.options` and nothing about them has changed; they are
  simply no longer listed in `__all__`, because exporting a mixin promises its shape to
  anyone who subclasses it and that is a larger commitment than an options dataclass. Only
  `from all2md.options import *` is affected.
- **A dropped keyword argument is now diagnosed by which mistake it was.** A name that is an
  option of no format still reports as `Unrecognized keyword arguments were ignored` — the
  typo case #273 was about. A name that is a real all2md option the conversion's formats
  simply have no field for (`pages` on a markdown parse, `flavor` on an HTML render) now
  says so instead of telling the caller to check for a misspelling they did not make. Both
  can arrive from one call, as two warnings. `to_ast` and `from_ast` previously stayed silent
  for the second case while `to_markdown` warned; they now agree, which closes the last gap
  #273 left open. Callers who pass a real-but-inapplicable option to `to_ast` will see a
  warning where they saw none — it is telling them the option did nothing.

### Fixed

- **A withdrawn PMC article no longer takes the whole born-digital lane down with it.** The
  committed manifest pins each article's SHA-256, which guarantees what the bytes *are* but
  says nothing about whether they are still served — and PMC reprocesses articles and drops
  the superseded version. `PMC11000011.1` was fetched successfully one morning and 404'd that
  same evening, from two networks, with `.2` and `.3` equally absent (#329). The lane's only
  response was to abort the load, so a single upstream withdrawal made the corpus unscoreable
  on any machine without a warm cache, and the monthly scheduled run would have begun failing
  regardless of anything in this repository.
  A 404 is now recorded rather than raised: the article lands in
  `CorpusSnapshot.unavailable`, the snapshot stops reporting itself as `complete`, and the ids
  appear in the payload as `corpus.articles_unavailable` (payload schema 3) and in the CLI
  summary beside the article count. That last part is the point — a score over 65 of 66
  articles is a different measurement from one over 66, and nothing downstream could
  previously tell. Tolerance is capped at a tenth of the selection, and losing every article
  is spelled out separately so a one-article run cannot pass having scored nothing. Transient
  failures and digest mismatches are still fatal, because those are claims about the bytes
  rather than about the object's existence.
- **The PDF optimization page no longer compares two different corpora.** It led with
  "reduced the corpus benchmark from 21.4 minutes to 6.7 minutes — a 3.2x improvement",
  taken from the two committed reference runs' corpus-wide totals. The arithmetic is right
  and the comparison is not: the runs cover **160 and 149 documents with 115 in common**,
  and the `arxiv` overlap is **zero** — that source samples the most recent cs.CL
  submissions and the runs are nine days apart. Documents present in only one run account
  for 46% of the baseline's wall time and 86% of the optimized run's, so the headline
  measured a change of corpus as much as a change of code. The same applies to the PDF
  percentile rows: both runs have 80 PDFs, 30 of them different papers.
  The page now leads with the **115 shared documents: 11.5 minutes to 55.4 seconds, a
  12.4x improvement** — a defensible figure, and a larger one than the number it replaces.
  The `govdocs1` rows (p50 30x, mean 12.7x) and the `000887.pdf` case study (10.7x) were
  already sound, because that shard is fixed, and they remain.
- **Three places called the corpus sample "deterministic" or "reproducible" when two of its
  four sources are neither.** `corpus.toml` has marked `arxiv` and `poi`
  `reproducible = false` all along, and `benchmarks/corpus/README.md` contradicted itself
  between its opening line and its own reproducibility section. Roughly 60 of 160 documents
  can differ between runs, which is exactly the trap the entry above fell into.
- **The born-digital benchmark workflow no longer discards the scorer's exit status.** It
  pipes into `tee` without `set -o pipefail`, so `tee` supplied the exit code and a
  traceback in the summary file went green. The lane is ungated on fidelity by design;
  that was never a reason to lose a hard crash as well.
- **`report-fail-under` is a measurement again instead of a constant.** The GitHub Action
  advertises it as "fail if any document's conversion confidence falls below this score",
  and for most formats it could not fail at any threshold. `all2md report` returns a
  hardcoded score of **100** banded `not_assessed` whenever no detector ran for the
  document's producer — which is every markdown, text, docx, pptx and html input, PDF
  being the only richly instrumented format. `all2md.confidence` names this "a vacuous 100
  that means 'no detector ran', not 'verified clean'"; the gate read `score` and discarded
  `band`, so an empty file, a valid file and a deliberately broken file all passed
  `--report-fail-under 100` identically.
  The gate now reads the band. An unassessed document is neither a pass nor a failure: it
  is reported as *not assessed*, excluded from the threshold comparison, and never
  rendered as a bare 100. If a threshold was set and **nothing** could be assessed, the run
  is a configuration error — the same class as an empty glob, and exit 2 rather than 1, so
  it cannot read as "your documents failed". A mixed corpus keeps working; only a wholly
  unassessable one is refused.
  This repo's own CI was one of the affected consumers: `--report-fail-under 100` over
  `*.md` has been dropped from the docs gate, because Markdown can never satisfy it
  honestly. Fidelity remains gated at 100.
- **The Semgrep security scan actually scans again.** It had been reporting success without
  reading a single rule since 2026-07-01. `semgrep/semgrep-action@v1` pins semgrep 1.36.0,
  which cannot parse registry rules carrying `severity: MEDIUM`, so every run died on
  `ValueError: invalid rule severity value: MEDIUM` — and the action wrapper swallowed the
  non-zero exit. The last genuine scan was 2026-06-30 (`Found 0 findings from 1059 rules`,
  57 seconds); every run after it finished in 11–16 seconds having loaded nothing. Because
  `Security Scan (Semgrep)` is both a required check on `main` and a release gate, **v1.11.0
  published through a gate that was structurally incapable of failing**.
  `SEMGREP_APP_TOKEN` was never set either, so the old comment's reasoning about a cloud
  ruleset described a token-authenticated scan this job had never performed. The CLI now runs
  directly against the pinned `p/python` and `p/security-audit` rulesets, which needs no
  token.
  A **positive control runs first**: semgrep is pointed at a deliberately vulnerable file
  written at run time, and the step fails if it reports *no* findings. That is the specific
  failure that went unnoticed for six weeks — a scanner that finds nothing because it loaded
  nothing looks exactly like a clean repository.
  The first working run scanned 1241 files with 346 rules and reported **18 findings**, of
  which **2 are in shipped code**: both the deliberate `autoescape=False` in the Jinja
  renderer, which emits Markdown rather than HTML. That line already carried a `nosemgrep`
  for one rule id; the new ruleset flags it under a second, which nothing could have noticed
  while the job was crash-passing. The remaining 16 are in `tests/`, `benchmarks/` and
  `stubs/` — none of which the wheel ships — so the blocking scan is scoped to `src/` and
  those are triaged separately rather than blocking a release.
- **The two external ground-truth lanes no longer disagree about which dimensions may support
  a verdict.** `block_structure_similarity` compares block-category sequences without ever
  inspecting the text underneath, so content-free output scores 1.0 on it (issue #256). The
  born-digital lane measured that directly — against deliberately damaged output it *rises*
  when half the emitted content is deleted, and it separates own-page from wrong-page output
  by only ~0.06 — and refused to gate on it. The scanned-page ratchet went on comparing it
  against a tolerance every month. One project cannot hold both positions, and the one backed
  by measurement is the refusal, so the declaration now lives in one shared
  `benchmarks/omnidocbench/dimensions.py` that both lanes read.
  Not gated is not unchecked: a run whose `block_structure_similarity` is missing, malformed,
  out of range, or inconsistent with its own recorded page scores is still red. Only the
  comparison of its value against the baseline is skipped, because a number that moves the
  wrong way under damage cannot be evidence of a regression *or* of an improvement. The gate
  now prints a `NOT GATED` line naming the dimension and why on every run, pass or fail —
  a gate that quietly stops comparing something reads exactly like one that compared it and
  found it fine.
- **`python -m all2md.cli` runs the CLI instead of refusing to start.** `python -m all2md`
  worked; the `cli` package had no `__main__.py`, so Python answered `'all2md.cli' is a
  package and cannot be directly executed`. That fails *before* argparse sees the arguments,
  which makes it worse than an ordinary unknown-command error: every invocation fails
  identically no matter what follows it, so anything checking whether the CLI accepts a given
  flag gets the same answer for a real flag and an invented one. Both entry points now reach
  the same `main()`, and tests assert they can still *reject* an unknown flag, since an entry
  point that cannot start looks exactly like one that accepts everything.
- **Seven CLI flags the documentation named do not exist, and now the docs say what does.**
  Most followed one rule the docs had backwards: a boolean option generates only the flag that
  *changes* its default, so `require_https=True` yields `--html-network-no-require-https` and
  there is no positive form to type. Documented as `--html-network-require-https`, and worse,
  as **"Default: Disabled"** when HTTPS is in fact required by default — the one entry where
  believing the docs would have left someone thinking transport security was off when it was
  on. `--html-network-max-remote-asset-bytes` was a renamed option still documented under its
  old name *and* its old value (the real one is `--html-max-asset-size-bytes`, 50MB not 20MB).
  `--markdown-page-separator-template` was filed under Markdown but belongs to the paginated
  parsers, which its own `document.pdf` examples already showed. Also corrected:
  `--pptx-slide-numbers` → `--pptx-include-slide-numbers`, `--pdf-detect-columns` →
  `--pdf-no-detect-columns`, `--output-type` → `--output-format`, and `--rich-word-wrap`,
  which never existed alongside the `--rich-no-word-wrap` documented directly beneath it. A
  test now fails if any prose page names a flag the CLI will not accept.
- **Table captions survive a Markdown round trip.** Markdown has no caption syntax, so the
  renderer demoted `Table.caption` to an italic paragraph — which a reader could see, but
  which came back as ordinary prose, so the trip lost the caption *and* gained a `Paragraph`
  node that was not in the input. The caption is now written as that same italic paragraph
  followed by an `<!-- all2md:table-caption -->` marker, which the Markdown parser folds back
  into `Table.caption` along with the paragraph. Readers still see the caption, the AST comes
  back with the node count it started with, and since the marker carries no copy of the text,
  editing the visible line edits the caption. The fold is deliberately narrow: a bare marker,
  a marker with no table after it, or an italic paragraph with no marker are all left alone.
  `comment_mode="ignore"` suppresses the marker, and the caption then degrades to the italic
  paragraph as before. This was the last of the four formats in #237 — asciidoc, rst and org
  already round-tripped their captions (#237).
- **`json_to_ast` no longer crashes on explicit JSON nulls.** A producer outside this library
  routinely writes `null` for a field it has nothing to say about, and `"children": [null]`,
  `"content": null` or a null `metadata` object reached the node constructors unchanged. The
  failure then surfaced much later, inside a renderer, as a `TypeError` naming nothing that
  would help. Null list and object fields now read as empty, null child entries are skipped,
  and a field that is structurally required — a `Heading` level, a `List` ordered flag —
  raises a `ValueError` naming the node and the field instead of defaulting to something
  plausible. Thanks to @santhreal (#265).
- **"Your PyMuPDF is too old" now says so instead of raising `TypeError`** (PDF). The version
  guard built its message by joining PyMuPDF's version tuple, which holds ints, so the one
  branch that exists to tell a user to upgrade crashed from inside itself and reported
  nothing useful. It also reconciles the minimum version, which had drifted to three
  different values: the runtime guard demanded 1.27.2 while the converter's declared
  dependency — the number `list-formats` prints and dependency errors quote — still said
  1.26.4. Both now read one constant.
- **Two columns that start level are read left-to-right, not by a hairline** (PDF). Blocks
  were ordered on `y` alone, so on a page whose gutter is too narrow for column detection
  to split, whichever column's top edge happened to be a fraction of a point higher was
  read first — and that decided the order of the entire page. On page 16 of `PMC7500012.1`
  the two columns begin at `y=89.708191` and `y=89.702942`, five thousandths of a point
  apart, and the references came out running 39–61 and then 19–38: a document that looks
  correct and is not. Blocks whose tops fall within a twentieth of the page's average line
  height are now treated as starting on the same row and ordered by `x`. That is a
  size-relative measure rather than a constant, since what reads as "level" scales with the
  type size, and it is deliberately small: it only reaches blocks that begin at effectively
  the same height, where the `y` order was noise to begin with. Measured on the PMC
  born-digital corpus (117 pages), reading-order similarity rises from 0.779 to 0.785 mean
  and 0.821 to 0.835 median, with block structure and text content up slightly and tables
  and whole-article recall unchanged — no dimension regressed.
- **`<del>`, `<s>`, `<sup>`, `<sub>` and `<mark>` survive a Markdown round trip.** mistune
  hands raw inline HTML through untouched, so the Markdown parser produced loose
  `HTMLInline` nodes rather than the AST node that already existed for the meaning; the
  default `html_passthrough_mode="escape"` then escaped them on the way back out and
  `a <del>x</del> b` returned as `a &lt;del&gt;x&lt;/del&gt; b`. They now fold into
  `Strikethrough`, `Superscript`, `Subscript` and `Mark` the way `<u>`/`<ins>` already
  folded into `Underline`, and render as `~~x~~`, `^x^`, `~x~` and `==x==`. The existing
  constraints are unchanged: a tag carrying attributes stays raw HTML, because the
  attributes hold information the node cannot, and an unmatched opener or stray closer
  stays raw rather than being guessed at.
- **`<mark>` no longer disappears when parsing HTML.** It was listed as an inline element
  but had no handler, so it fell through to the generic unwrap and the highlight was
  dropped outright — `<mark>x</mark>` became a bare `x`. Unlike the Markdown side this was
  silent loss rather than escaping, so no round-trip text comparison would have noticed
  it; a golden snapshot had captured the damaged output as expected. Same gap `<ins>` had.
- **PyMuPDF's layout advisory no longer lands inside the converted document** (PDF).
  PyMuPDF prints `Consider using the pymupdf_layout package for a greatly improved page
  layout analysis.` with a bare `print()` — not a warning, not a log record — the first
  time `find_tables()` runs in a process where `pymupdf.layout` is not installed. all2md
  writes converted documents to stdout, so the advisory arrived *inside the document*:
  `all2md report.pdf > report.md` made it line one of the markdown, and any pipeline
  reading all2md's stdout got it as content. This was the common case rather than an
  exotic one — `pymupdf-layout` is deliberately excluded from the `all` extra over its
  Polyform Noncommercial license, so the plain and `[all]` installs both hit it. all2md
  now opts out through PyMuPDF's own entry point when it opens a PDF; it ships that
  package as the `pdf_layout` extra and already reports its absence through its own
  dependency machinery, which writes to stderr.
- **`.tar.gz`, `.tar.bz2` and `.tar.xz` are accepted on the command line again.** Every
  read-side command collects inputs through one extension filter, and that filter compared
  `Path.suffix` — which returns only the last dot-separated component — against the set of
  registered extensions. `Path("bundle.tar.gz").suffix` is `".gz"`, which no converter
  declares, so the file was dropped before any converter saw it and the CLI reported
  `No valid input files found` about a file that was present, correctly named, and readable:
  `to_markdown("bundle.tar.gz")` had opened it all along. The split was exact — every
  single-part spelling (`.tar`, `.tgz`, `.tbz2`, `.txz`) worked and every two-part one
  failed. Matching now walks the tails of `Path.suffixes` longest-first, so `.tar.gz` wins
  where it applies while `report.2024.pdf` still resolves to `.pdf`. This reached `all2md`,
  `grep`, `search`, `view` and `watch` alike. The same rule now backs the interactive
  `batch` type table, so the extension it offers is the one its filter accepts.
- **`--zip` projects its namespaced options like every other path.** The CLI carries
  options fully qualified — `pdf.pages`, `markdown.flavor`, and the subcommand sections'
  own settings such as `view.dark` — and flattens them against the format that will
  actually handle each file. Every path that writes to disk does that per input file;
  `--zip` handed the whole namespaced dict to `convert()`, which matched none of it and
  reported the leftovers as the user's typos: `Unrecognized keyword arguments were
  ignored: ['view.no_wait', 'view.dark']`. Nobody typed those — they are the `[view]`
  section's settings, and the function that exists to drop them was never called on this
  path. Projection is now per item, so a mixed batch applies `pdf.*` to the PDFs and
  `html.*` to the HTML rather than to everything, matching what the same files get when
  converted to disk.
- **Packaging no longer warns the user about an `attachment_mode` it injected itself.**
  `create_package_from_conversions` forces `attachment_mode="base64"` so attachments stay in
  memory, then passed it to `convert()`; for a source format with no such option (markdown,
  txt) it was dropped and reported as an unrecognized keyword argument. The user never typed
  it. An ordinary `all2md *.md --package out.zip` said "Check the API documentation for valid
  parameter names" about a command line that was entirely valid. Library-internal call sites
  can now mark an option as their own, and the three that inject one — the CLI packager, the
  MCP server's `attachment_mode` from server config, and `convert`'s `flavor` shorthand — do.
  An `attachment_mode` the caller passed explicitly is still theirs and still warns.
- **Text rescued from a rejected table region is dehyphenated like any other prose** (PDF).
  When a detected table's grid turns out to be degenerate the region is emitted as a
  paragraph instead, and its text is recovered with `page.get_textbox()` — raw extraction,
  which returns the glyphs with their printed line breaks intact. Every other route into
  the AST passes through `dehyphenate_blocks()` first and this one did not, so a word broken
  across a line stayed broken: `Coroman-` and `del` never became `Coromandel`, and the word
  appeared **nowhere in the output at all**, which no text-recall measure notices because
  both fragments are still present. This is a growing path rather than an edge case — the
  layout model over-predicts tables, and each over-prediction routes a whole region's prose
  through it; on the page this was found on the predicted region covered the entire page
  body. On that article, 32 line-break fragments become 0 and 8 words reappear. The join now
  reads identically to ordinary prose, including where the two agree to leave a hyphen
  alone: a capitalised continuation keeps it (`Anglo-Saxon`) and a digit continuation is
  never merged.
- **A list marker set in a symbol font now starts a list** (PDF). Whether a line opened
  with a marker was decided by finding the first top-level `Text` node, which is the wrong
  question in both directions. A bullet set in a symbol font carries that font's flags, so
  it arrives wrapped — italic flags make `Emphasis(Text("-"))` — and the line has no
  top-level `Text` at all: it read as empty and never started a list, so one born-digital
  article's bullets came out as plain paragraphs each beginning with a literal `- `. In the
  other direction, reading past the first node to find *some* `Text` answers for the middle
  of the line, so a citation opening with a styled journal name, `Nature 12. 45-67`,
  reported a numbered marker and became a list item. Detection now descends into inline
  wrappers, and the marker is removed by character count so that it comes off even when it
  sits inside a wrapper or straddles two nodes. Reading the raw spans instead would not
  work, which is worth recording because it looks like the obvious fix: the parser rewrites
  four bullet glyphs (`U+F0B7`, `U+00B7`, `U+2022`, `U+25CF`) to `-`, and three of those
  four are not markers in their printed form, so detection has to run after that conversion
  rather than before it.

  A marker and the space that disambiguates it are also routinely *separate* spans, which
  is why **Word's second-level Courier `o` bullets** never became list items at all — the
  rule that an `o` must be followed by a space (so that "office" is not a bullet) could
  never fire, because the space was in the next node. Those bullets now nest under the
  item above them instead of landing as loose paragraphs between the items they belong to.

  That look-ahead is allowed **only for a bullet**, never for a number, and the restriction
  is the load-bearing part rather than a tidiness. A numbered marker arrives split exactly
  the same way — `Text("44.")` then `Text(" Konema, Nigeria …")` — and nothing in a PDF
  distinguishes the 44th bibliography entry from the 44th item of a list. Reading across
  that boundary turned reference lists into ordered lists, and since nothing carries a start
  number through, the renderer printed them from 1: reference 44 came out as item 1 and no
  citation in the body could be matched to its reference. A numbered marker must therefore
  be complete within one span, as it always was.

  Measured on the born-digital corpus over the twelve list-bearing articles that complete
  locally, list-item recall rises **0.231 → 0.269** and precision **0.116 → 0.141**; only
  three articles change at all. The items still missed are overwhelmingly ones the PDF
  prints with **no marker of any kind**, which no marker rule can reach.
- **A bulleted or numbered list is no longer collapsed into a single item** (PDF). The
  vertical gap between two list items is the same gap that separates two paragraphs, so
  the paragraph-break rule is suspended once a list has started — otherwise every item
  that wrapped would be split at its own second line. Nothing was put in its place, so an
  item could only end when its block did, and a whole list arrived as one item: one
  born-digital article emitted **1 list item for its 16 bullets**. A line carrying its own
  marker now starts the next item, whatever the spacing says. The rule is narrow on
  purpose — it applies only inside a paragraph already recognised as a list, so it cannot
  turn prose into one. Measured on the born-digital corpus, list-item recall rises
  **0.059 → 0.212** and precision **0.040 → 0.113**.
- **A heading that wraps onto a second printed line is now one heading** (PDF). A PDF has
  no notion of a wrapped heading — it has two lines of type — and each line reached the
  emitter on its own, so a long section heading became two sibling headings and an article
  title set on three lines became three `#`s. None of them matched the real title, so the
  text was there and the structure was not. A heading line now continues the heading
  directly above it when the two are at the same level, nothing was emitted between them,
  and the second sits within `HEADING_WRAP_GAP_RATIO` line heights of the first — the gap
  is a ratio rather than a point count so it means the same thing for a 24pt title and a
  9pt subheading. Two headings that genuinely follow one another are separated by the
  space above a new section, which is what puts them beyond it, and a second line opening
  with its own numbering starts a new heading however tightly it is set. Measured on the
  born-digital corpus, section-title recall rises **0.729 → 0.766** and precision
  **0.507 → 0.623** — 231 headings emitted for 188 real titles, down from 270, so the
  join removes 39 duplicate headings as well as recovering 7 real ones.
- **A lone math glyph is no longer promoted to a heading** (PDF). Heading classification
  validated a candidate by font size, bold/all-caps requirement, maximum length and an
  internal-sentence-boundary check, and never asked whether the text contained a letter.
  Large delimiters are set in a symbol font well above body size, so they cleared the size
  gate and passed every remaining one — short, non-empty, no sentence boundary — and were
  emitted as headings from inside displayed equations. One chemistry paper in the
  born-digital corpus produced **179 headings for its 9 sections, 122 of them a single
  Private Use Area glyph** (∑, ∫, large parentheses and brackets); it now emits 55, with
  its real headings untouched and its text content byte-identical once heading markers are
  stripped. The gate is `str.isalnum`, not an ASCII character class, precisely so that
  headings in CJK, Cyrillic, Arabic, Devanagari, Greek and Hangul still qualify — an ASCII
  test would have deleted every one of them while fixing this.
- **Section headings inside a multi-line block are no longer flattened to prose**
  (PDF, requires `pymupdf-layout`). Layout labels were assigned per *block*, by IoU against
  the model's predicted region. That is a fair test only when a block is one semantic unit,
  and PyMuPDF returns a whole journal column as a single block — so a two-line heading
  inside it scored an IoU near 0.03 against its own block and its `section-header` label was
  discarded before anything could use it. Measured on the born-digital corpus, **54% of
  `section-header` predictions never reached a block**, the median miss being a block 38x
  the prediction's area; the same plumbing lost 52% of `list-item` and 51% of `page-header`
  labels. Labels are now also stamped per line, by containment rather than IoU — a line
  inside a correct region has a low IoU with it by construction — and the heading path
  consults the line's own label before the block's. Against JATS section titles on 12
  articles, the share emitted as headings rose from **0.420 to 0.729** (79 → 137 of 188)
  for five additional headings not backed by a title. Two articles went from 0/32 and 3/33
  to 24/32 and 26/33. Nothing else on the corpus moved: text recall is identical to the
  digit in both arms (95.6% of attainable overall; `title` 94.2%, `text_block` 96.3%,
  `table` 96.7%), reading order is unchanged at 0.779, and `block_structure_similarity`
  rises 0.548 → 0.567 — a change in structure and nothing else, which is what was intended.
  This is the same class of defect as the partial table region fixed above: a block is the
  wrong unit to judge, and the fix is to judge the line.
- **The structural half of heading detection is now measured.** The corpus lane scored
  `title` as *text recall*, which cannot distinguish `## Materials and Methods` from a bare
  paragraph carrying the same words — a parser that flattened every heading in the corpus
  would have scored 1.00 on it. Note the ground truth for this is section titles
  specifically: the oracle's `title` kind also maps `article-title`, which appears inside
  every bibliography `<ref>`, so scoring headings against it rewards exactly the wrong
  behaviour on a 60-reference article.
- **A table region covering part of a text block no longer deletes the rest of that block.**
  Blocks a table region covers are withheld from the text stream, because the
  region is emitted in its own right — as a table, or as a paragraph when the grid is
  rejected — and emitting both would duplicate it. That decision was made per block on a
  majority-area test, so a region covering more than half of a block removed the whole
  block. But "more than half" is not "all of it": PyMuPDF returns a full-height journal
  column as a single block, so a region predicted over its lower half cleared the bar for
  the entire column and the upper half was carried out with it — deleted outright, since
  the re-emitted region text does not include it. On page 16 of one benchmark article this
  silently removed nine reference entries, a region over y=380–733 of a column spanning
  y=90–733 taking 54.8% of it and everything above with it. Coverage is now judged per
  line: lines a region covers are still withheld, and whatever lies outside every region
  survives with its bounding box tightened to what remains, so reading order still sorts
  correctly against the table it precedes. A line straddling a region boundary is assigned
  by the same majority rule rather than duplicated or dropped by both sides. Lines that are
  blank or whitespace are not rescued: those border a table region routinely, and emitting
  them would replace a dropped block with an empty paragraph. Measured on 20 articles of the
  PMC born-digital corpus, title recall of attainable rose from 97.6% to **99.2%**, and the
  four full-height column drops the corpus contained fell to two.
- **Words no longer run together where a bold or italic run wraps onto the next line.** Lines
  of a paragraph are joined with a separator space unless the text already ends with
  whitespace there, and the check that decides this walks back to the last text leaf, which
  may sit inside a `Strong`/`Emphasis`/`Link`. It conflated two different answers from a
  wrapper — "its text does not end in whitespace" and "it holds no text at all" — and treated
  both as *keep looking*. A line ending in a styled run therefore fell through to whatever
  preceded that run, and if *that* ended with a space the separator was suppressed and the
  two halves were concatenated: `negotiating Roang on` + `Lamotrek Atoll` came back as
  `Roang onLamotrek`. The two runs then looked adjacent to the inline consolidator, which
  merged them into a single node, so the space could not be recovered downstream either.
  The walk now distinguishes "no text here" from a definite verdict about the join point.
  This affects any wrapped styled run, not one document kind, but it surfaced through
  bibliography entries on the PMC born-digital corpus: a wrapped reference title is short
  enough that one bad join costs it more n-grams than a recall threshold allows, while a long
  paragraph absorbs the same damage unnoticed. Over a 20-article subset it recovers **16 of
  the 33** unrecoverable titles with **none newly lost**, taking `title` recall of attainable
  from **95.4% to 97.6%**; one review article with a large reference list goes from 22 lost to
  6. The remaining losses are a separate defect — text genuinely absent from the output rather
  than reflowed — and are still open.
- **Auto-mode OCR no longer discards a good text layer because the page has figures on it.**
  In `mode="auto"` the decision to OCR a page was made by summing the area of every image on
  it and comparing that to `image_area_threshold` (then 0.5) — *regardless of how much text
  the page already had*. Since `preserve_existing_text` defaults to `False`, a page that
  tripped this had its publisher-supplied text thrown away and re-read from a picture. On the
  PMC born-digital corpus, characterized as **0.0% scan-shaped**, this fired on 20 pages
  across **11 of 66 articles**; every one of those pages had real extracted text (median 536
  characters, up to 1998).
  Two separate faults. Summing image areas does not measure whether a page is a scan: one
  affected page carried six figure panels covering a tenth of the page each, which summed
  past the threshold while nothing on the page was remotely page-sized. And the threshold sat
  far below where scans actually live. The trigger now measures the **largest single image**,
  and the default is **0.8**. That boundary is calibrated rather than picked: across 101
  scanned pages the largest image covers exactly 100% of every one, while across 851
  born-digital pages it never passes 64% (median 13% of pages carrying any image at all).
  Note the threshold's meaning changed with its default, so an explicit
  `image_area_threshold` is now read against the largest image rather than the summed area.
  The narrowing was checked in both directions: a real scan raster carrying a thin text layer
  — a running header, which clears `text_threshold` so only this branch can reach it — still
  triggers OCR, and reverting the measure makes the born-digital pages fire again. Measured
  over the 11 affected articles: `text_content_similarity` median 0.515 → 0.599,
  `block_structure_similarity` mean 0.530 → 0.563, whole-article recall of attainable 94.6% →
  95.1%, and 9 of the 11 articles stop OCR'ing entirely. Table scores and `title` recall are
  unchanged, and the 55 unaffected articles are untouched by construction — exactly 16 of the
  corpus's 750 page decisions change, all of them from OCR to no-OCR.
- **Borderless tables in layout-predicted regions are recovered instead of being emitted as
  prose.** With layout analysis on (`pdf_layout`), a region the layout model predicts to be a
  table was searched with PyMuPDF's default `find_tables()` strategy, which requires ruling
  lines on both axes. Journal tables are typically booktabs-style — horizontal rules only, or
  none — so the search found nothing and the region was demoted to a paragraph. On the PMC
  born-digital corpus that was **0 of 31** such regions recovered. The parser's own
  `layout_region_not_tabular` telemetry made this look like guards rejecting tables they had
  found; instrumenting the branch showed no grid was ever found to reject, and that the event
  also fired a second time on regions whose specific rejection reason had already been
  recorded, double-charging the confidence score. Text-alignment detection is now tried as a
  fallback, and the duplicate event is gone.
  Because that fallback has no ruling lines corroborating it and the layout model over-fires,
  it is held to one extra test the line strategies are not: its columns must not cut through
  words. Without it, a mis-predicted region rendered a page of abstract prose as a
  seven-column table of half-words (`study was condu | cted to explore`) — every table metric
  improved while whole-article recall fell from 92.6% to 83.8%. Grid shape, reading-order
  preservation and region corroboration (ruling lines, a `Table N` caption) were each measured
  as guards and each failed to separate real tables from gridded prose; whole-word integrity,
  measured against the page's own unclipped word segmentation, separates them cleanly. Net
  effect on a 12-article subset: tables emitted 4 → 12 of 32 expected,
  `table_content_similarity` mean 0.075 → 0.241, `table_structure_similarity` 0.091 → 0.235,
  with whole-article recall unchanged at baseline.
- **Scanned PDFs now keep their block structure instead of collapsing to one paragraph.**
  Every OCR'd page previously projected as exactly one `Paragraph` — no `Heading`, no
  `Table`, no list structure — because the OCR result was returned as a flat string and
  wrapped in a single synthetic block spanning the whole page, with one line, one span and
  a hardcoded font size. Everything downstream of OCR segments on block, line and span
  geometry, so column detection, header/footer trimming, table-region filtering and
  block-to-node conversion all received one page-sized rectangle and had nothing left to
  work with. Measured across all nine OmniDocBench data sources: 33 semantic blocks over 36
  pages against 704 annotated regions. It was specific to the OCR path — under the same
  parser policy, born-digital PDFs emit 7–20 blocks per page with real headings and tables.
  Tesseract already assigns block, paragraph and line numbers and per-word boxes;
  `image_to_string` discards them and `image_to_data` reports them, so OCR now returns
  paragraphs mapped back into PDF points and the parser emits one block each. Engines that
  cannot report layout, and any failure recovering it, fall back to the previous behaviour
  rather than losing the page.
- **Scanned multi-column pages no longer interleave their columns.** Sorting blocks by
  vertical position assumes a column is one top-to-bottom run. OCR paragraph boxes are
  tight to their glyphs rather than the wide regular blocks column detection looks for, so
  a two-column scan was read as one column and the sort then alternated left and right
  fragments — turning a reference list into "Norlund / 1997. Occupational / NRC / Sluiter".
  The OCR engine already emits blocks in reading order across columns, so that order is now
  preserved rather than rebuilt from geometry. Both fixes are scoped to OCR-derived blocks;
  PDFs with a text layer are unaffected, and tests pin that.
- **Scanned pages now carry usable positions.** Because paragraphs are real blocks, each one
  reaches the AST with its own `SourceLocation.metadata['bbox']`. A scanned page went from a
  single box covering the entire page to 54 distinct ones, so a citation into an OCR'd
  document can resolve to a region rather than to "somewhere on this page".

## [1.11.0] - 2026-08-04

### Added

- **Tests: generative round-trip fuzzing across the format matrix.** `tests/document_strategies.py`
  builds arbitrary `Document` trees with Hypothesis and feeds them to `roundtrip_report`
  for all 24 round-trippable formats, behind four gates: every format must be classified
  (so a newly registered one cannot silently skip the fuzzer), `ast` must score exactly
  100 as the control, no format may raise outside a known-crashes allowlist, and shapes
  drawn from previously fixed defects must survive the trip. Both allowlists are
  `xfail(strict=True)`, so they can only shrink — fixing an entry turns it into an
  XPASS and fails the build until it is removed. It found six crash classes and a set
  of invariant gaps on existing formats, now filed as issues. Thanks
  [@santhreal](https://github.com/santhreal) (#204).
- **Tests: external PDF fidelity against pinned OmniDocBench ground truth.**
  `benchmarks/omnidocbench` downloads the immutable 981-page v1.0 corpus, calls
  `all2md.to_ast` once for each page, and compares AST text, tables, formulae, and reading
  order directly with annotation fields. Dimensions the parser cannot yet express are reported
  as unsupported instead of scored, so absent capabilities cannot earn credit. A fail-closed
  ratchet records score denominators, variance, and exact page scores, rejects
  corpus, oracle, parser-policy, parser-runtime, or conversion drift, and requires review for
  both regressions and improvements. The full lane runs only on a monthly schedule or manual
  dispatch. Pull request and release CI keep using synthetic, network-free tests. The first
  baseline is recorded: text content 0.5058, reading order 0.6034, block structure 0.1176
  over all 981 pages.
  Exact reproduction of the annotation scores 1.0, and no degradation of it scores higher:
  checked across eleven degraded variants and all six dimensions that then existed, on all
  981 pages, plus the
  variants that sweep did not cover — every one of its variants *deleted* blocks, so output
  that kept the block structure and destroyed the content, or kept both and only re-chunked,
  went untested. Both went on to matter. Blanking every block scored a perfect reading order,
  so a block now has to be located before it votes on the ordering; and pairing emitted blocks
  against annotated ones one-to-one scored segmentation rather than order, so that text
  reproduced *exactly* but emitted as a single block scored 0.0. The first full-corpus run put
  894 of the 981 pages at exactly zero, 128 of them scoring 0.9 or better on text content.
  Blocks are now located inside the concatenated output, which is blind to how it was chunked,
  and the block-category sequence is reported on its own as `block_structure_similarity` —
  segmentation is a real question and a different one from ordering. Read that dimension as a
  granularity ratio rather than a quality score: it is bounded by the ratio of the two block
  counts, it never inspects the text under a block, and it is independent of the other two
  (+0.03 and +0.05, where those two correlate +0.84).
  Thanks [@santhreal](https://github.com/santhreal).
- **The OmniDocBench lane records what its corpus actually contains.**
  `provenance.corpus_characterization` counts how many pages carry a text layer, vector
  drawings, or the full-page-image shape of a scan, and how many documents the parser ran
  OCR on. The lane was built, gated and baselined before anyone asked that question, and the
  answer changes what the scores mean: every page in the pinned corpus is a raster, so they
  grade OCR rather than the PDF text and table paths. Counted from the PDF directly rather
  than from a projection, so a parser change cannot alter what the corpus is reported to
  contain, and excluded from the gate's identity fields so evidence like this can be added
  without invalidating a recorded baseline. Every page of a document is measured, not just
  its first — a title page is not a sample of the article behind it — and the scan shape is
  decided by image *area*: a page counts as scanned when one image covers at least 80% of
  it. Calibrated against 49 pages of scanned journal back-catalogue, where the largest image
  covered exactly 100% of every page, and 101 pages of modern born-digital articles, where
  the largest figure reached 61%. The earlier rule of "exactly one image and no vector
  drawings" was wrong in both directions on that sample: it fired on born-digital pages
  carrying a single figure, and missed scans that ship a second small raster beside the page
  image.
- **An erased benchmark dimension no longer reads as a verdict on the parser.**
  `unsupported_dimensions` said "all2md emitted no Table nodes on N converted page(s)",
  which names one side of a two-sided fact. On this corpus it is the wrong side: every page
  is a full-page raster, so the PDF table path never runs and there is nothing for it to
  have missed. The message now states the parser's output, how many pages carry ground truth
  for the dimension, and how many of the characterized pages are full-page images, then
  points at `provenance.corpus_characterization` and leaves the cause to the reader (#257).

### Changed

- **A `str` that names a missing file now raises instead of becoming the document.**
  Every text parser accepts a `str` that may be either a file path or the document
  content, and nothing in the signature distinguishes them — so each parser guessed, and
  the library guessed two different ways. Fifteen parsers fell through to "it must be
  content", which meant a typo in a filename produced a one-line document containing the
  filename: `MarkdownToAstConverter().parse("does_not_exist.md")` returned a `Paragraph`
  reading `does_not_exist.md`, which downstream is a successful conversion of the wrong
  thing. The other three (`csv`, `fb2`, `rtf`) read *every* `str` as a path, so raw
  content was unusable. Both halves now go through one classifier in
  `all2md.utils.inputs.resolve_str_input`, so all 18 agree: raw content parses, and a
  string that looks like a path but does not resolve raises `FileNotFoundError` naming
  the escape hatches. "Looks like a path" is deliberately narrow — no whitespace, no
  `://`, and ends with an extension all2md knows — so prose such as `"read config.json"`
  or `"Visit https://example.com"` is still content. Callers who pass content that fits
  that shape should pass `bytes` or `io.StringIO`; `Path(...)` still always means a path.
  `ini`, `json`, `toml` and `yaml` also stop re-wrapping typed all2md failures as
  `ParsingError`, so the more specific exception survives (#233).
- **Type inference no longer reads `1` and `0` as booleans.** With `type_inference=True`,
  the JSON, YAML and TOML renderers treated the table cells `1` and `0` as `true`/`false`,
  so an `age` column of `1` serialized as a boolean. They are now integers; `true`/`yes`/`on`
  and `false`/`no`/`off` still infer as booleans, matching YAML 1.1. Output changes for
  anyone who relied on `1`/`0` inferring as booleans. Thanks
  [@santhreal](https://github.com/santhreal) (#202).

### Fixed

- **Bold and italic no longer swallow the images, links and code they wrap.** The inline
  consolidator asked `_has_nested_formatting` whether a `Strong`/`Emphasis` held anything
  worth recursing into, and that check looked only for nested `Strong`/`Emphasis`. A node
  wrapping an `Image`, `Link` or `Code` therefore looked like a plain-text node, and the
  fallthrough path rebuilt it from its concatenated text alone. An `Image` contributes no
  text, so `**![alt](img.png)**` rebuilt to an empty `Strong` and rendered as the empty
  string — the image and the paragraph around it both vanished, with no error anywhere.
  Any non-`Text` child now counts, so the node
  is recursed into instead of rebuilt. `Strikethrough`, `Mark`, `Underline`, `Superscript`
  and `Subscript` are consolidated recursively too, rather than passed through untouched.
  Thanks [@santhreal](https://github.com/santhreal) (#264).
- **HTML table cells keep their `colspan`, `rowspan` and alignment.** The parser read a
  cell's alignment only to build the table's column-alignment list and dropped the span
  attributes on the floor, so `<td colspan="2">` parsed as an ordinary cell and the merge
  no longer existed by the time anything rendered. All three now land on the `TableCell`
  itself, and a span that is missing, non-numeric or below 1 falls back to 1 rather than
  raising. Spans now survive HTML→HTML, DOCX and AsciiDoc round trips; Markdown has no
  span syntax, and its renderer still does not pad for a spanned cell, so a `colspan="2"`
  there continues to put the following cell in the next column.
  Thanks [@santhreal](https://github.com/santhreal) (#266).
- **A nested EPUB table of contents is no longer flattened to its top level.** ebooklib
  returns a TOC as a tree, where a section with children is a `(Section, [children])`
  tuple, and the builder iterated it one level deep — keeping entries that had a `.title`
  and silently discarding every tuple. A book that nested its chapters under parts
  emitted the parts and nothing else. The TOC is now walked recursively, one heading level
  per level of depth, clamped at 6.
  Thanks [@santhreal](https://github.com/santhreal) (#267).
- **A Word or ODT heading deeper than level 6 no longer crashes the conversion.** `Heading`
  validates its level as 1–6 in `__post_init__`, but the DOCX parser passed through
  whatever number it matched in a `Heading N` style name and the ODT parser whatever
  `outlinelevel` said. Word ships built-in styles through `Heading 9`, so an ordinary
  document raised `ValueError: Heading level must be 1-6, got 7` and converted not at all.
  Both parsers now clamp into range.
  Thanks [@santhreal](https://github.com/santhreal) (#262, #263).
- **A null path item or `components` section no longer crashes an OpenAPI spec.** YAML lets
  a key be written with nothing under it — `/pets:` or `components:` on a line by itself —
  and that parses as `None`, which is legal in a spec that is still being filled in. Both
  were then used as dictionaries (`path_item.items()`, `components.get("schemas")`) and
  raised `AttributeError`. Non-dict path items are skipped, and a null `components` now
  falls back to Swagger 2.0's `definitions` the same way a missing one always did.
  Thanks [@santhreal](https://github.com/santhreal) (#260, #269).
- **An escaped pipe in a PDF table cell no longer splits the cell or doubles its backslash.**
  The markdown-table fallback in the PDF parser split rows on every `|`, so a cell
  containing `\|` fractured into two cells. Escaped pipes are now masked before the split
  and restored as a bare `|` — the AST holds unescaped text and the Markdown renderer adds
  the backslash back on the way out, so restoring the backslash here as well would have
  escaped it twice and emitted `\\|`.
  Thanks [@santhreal](https://github.com/santhreal) (#268).
- **Table captions survive a round trip in AsciiDoc, RST and Org.** All three have a
  caption syntax and none of them used it in both directions. AsciiDoc already *wrote*
  the caption as a `.My caption` block title, and its parser ignored the line, so the
  caption made the trip out and not the trip in. RST emitted a bare grid with nowhere
  to put one; it now uses the `.. table::` directive, which takes the caption as its
  argument and the table as its indented body, and reads it back. Org emitted nothing;
  it now writes the `#+CAPTION:` affiliated keyword. Doing that also narrowed the
  filter that keeps `#+TITLE:` and friends out of the body text, which previously
  dropped every `#+KEYWORD:` line and would have eaten the caption with them — it now
  works from a list of genuinely document-level keywords. One visible consequence: an
  RST table caption that used to vanish on conversion now reaches the output, so
  RST→Markdown gains an italic line above the table. Markdown has no caption syntax
  and its arm of this is still open (#237).

- **AsciiDoc and Org: an ordered list keeps the number it starts at.** Both formats
  renumber a list themselves, so `1.` through `n.` is all either one preserved and a
  `List(start=5)` came back as `start=1`. The two lost it at opposite ends. AsciiDoc
  emitted no marker at all; it now writes the `[start=N]` block attribute, and the
  parser reads it (and consumes it, so it cannot attach to a later list). Org *did*
  emit the number — a literal `5.` — but Org renumbers from 1 unless the first item
  carries an explicit counter set, so the information was in the document and thrown
  away by Org and by our own parser alike. The renderer now adds `[@5]` to the first
  item, and the parser reads both `[@N]` and, failing that, the list's own first
  number, which is what the Markdown parser already did. Hand-written `5. First` in
  Org therefore starts at 5 now (#239).

- **RST: all six heading levels are now distinguishable.** Two defects collapsed them,
  and both are visible on any document with more than a couple of heading levels. The
  renderer had five underline characters for six levels, so levels 5 and 6 shared `*`
  — and RST derives a heading's level from the order in which each underline character
  *first appears*, which makes two levels sharing a character the same level. The
  default gains a sixth character (`"`), and a repeated character is now rejected by
  `RstRendererOptions` rather than silently merging two levels. Separately, on the
  parsing side, docutils was promoting a lone top-level section's title to the document
  title and a lone subsection's to the subtitle. That takes both out of the section
  tree, so the depth count restarted underneath them: a document reading `Title` then
  `Section` came back with **both at level 1**, and six properly nested headings came
  back `[1, 2, 1, 2, 3, 4]`. Sections stay sections now (`doctitle_xform` off, as
  Sphinx does), so the level is the nesting depth. Bibliographic fields written under
  a title are still read as metadata — docutils only lifts them into a `docinfo` node
  when it promotes the title, so they are now read from the field list directly (#238).

- **AsciiDoc: heading levels no longer shift, and level 6 is no longer dropped.** The
  renderer added one `=` to every level, reserving a bare `=` for a document title it
  never actually wrote. Nothing read it back that way — the parser counts `=` and
  returns that number — so every heading came back one level deeper than it went in.
  Level 6 was worse than shifted: it rendered as seven `=`, which is not a heading at
  any level, so the node was dropped and six headings became five. AsciiDoc has exactly
  six markers for six levels, so all six only fit if level 1 is a single `=` — which is
  what the renderer's own docstring already claimed it did. Output changes: a level-1
  heading is now `= Title` rather than `== Title` (#236).

- **AsciiDoc: a table no longer gains a phantom column.** Rows were written with a
  trailing delimiter — `|A |B |` — and AsciiDoc reads whatever follows the final `|`
  as one more cell, so every N-column table parsed back as N+1. It was silent and it
  did not depend on the contents: a one-column table came back with two. The extra
  column also persisted into anything converted onward from that AsciiDoc. Each cell
  is now introduced by its own delimiter and the row ends with the last cell's content.
  Fixing the renderer exposed the matching parser gap: a span spec belongs to the cell
  *after* it, so canonical AsciiDoc writes `|A 2+|B`, and the parser only recognized
  the spec when it stood alone in its own segment — the form the old renderer happened
  to emit. Hand-written `|A 2+|B` silently lost the span. Both forms parse now. Output
  changes for anyone diffing rendered AsciiDoc tables (#235).

- **Org: a source block above the first heading is no longer deleted.** Text before the
  first `*` heading went through a filter meant to keep file properties such as
  `#+TITLE:` out of the body, and it dropped *every* line starting with `#+`. Org spells
  its block delimiters with the same prefix, so `#+BEGIN_SRC`/`#+END_SRC` were removed
  and the code between them re-flowed as a paragraph — an org file that opens with a
  code block silently lost it, while the identical block one line below a heading parsed
  correctly. Only `#+KEYWORD:` lines are filtered now, and never inside a block, so a
  `#+TITLE:` written in Org source stays source. `#+BEGIN_QUOTE` and `#+BEGIN_EXAMPLE`
  are also recognized for the first time — in *both* positions, since neither was ever
  handled: they used to reach the output as literal text, mangled on the way, because
  `+…+` is Org's strikethrough syntax and `#+BEGIN_QUOTE` therefore rendered as
  `#~~BEGIN_QUOTE`. A quote block becomes a block quote, an example block a fence with
  no language, and any block kind still unrecognized contributes its contents without
  its delimiters. Also: a bullet with nothing after it is now a list item. The item
  pattern required content, so `- \n- b` parsed as a one-item list (#240).

- **AsciiDoc: nested lists survive a round trip.** The renderer emitted a `+` list
  continuation before a nested list, which detaches it into a block of its own and
  leaves the `**` marker with no `*` parent at the level below it — output the AsciiDoc
  parser rejected with `Cannot nest to level 2 without a parent item at level 1`. Every
  document with a nested list was affected, not only the task-list shape the fuzzer
  first reported. Nesting is now carried by the marker alone; `+` is still emitted for
  code blocks, tables, block quotes and additional paragraphs, which do need it.
  Closing the round trip also required the parser to learn list continuations at all:
  it treated a lone `+` as the end of the list, so the item after an attached block
  started a fresh list with no parent to nest under, and valid hand-written AsciiDoc
  such as `* a\n** b\n+\nc\n** d` was rejected. Continuation blocks now attach to the
  open item and the list stays open (#206).
- **Rendering failures now always raise `All2MdError`, whatever the underlying library
  raised.** `from_ast` documents that failures surface as `All2MdError` subclasses, but
  renderers delegate to third-party libraries that raise their own types, and only some
  renderers translated them — `from_ast(doc, "pptx")` raised a bare `ValueError` and
  `from_ast(doc, "rtf")` a bare `KeyError`, so a caller writing the documented
  `except All2MdError` crashed instead. Probing the whole matrix showed 15 of the 24
  formats leaked, not just the two the fuzzer happened to expose, so the translation now
  happens at the single point every render passes through; a renderer that already raises
  `All2MdError` keeps its own message. The PPTX renderer, which guarded only its save
  step, and the RTF renderer, whose `render_to_string` was unguarded while `render` was
  not, are both brought in line with the DOCX renderer (#212).
- **HTML parser: nested tables no longer duplicate their cells into the outer row.**
  Cells were collected with a recursive `find_all`, so a table inside a `<td>` had its
  own `td`/`th` pulled into the enclosing row as well — a one-cell inner table turned
  `| inner |` into `| inner | inner |`. Only direct children are collected now, matching
  how the row walk already worked. Thanks [@santhreal](https://github.com/santhreal) (#199).
- **DokuWiki parser: a whole-line `<del>`, `<sub>` or `<sup>` keeps its formatting.**
  Those tags were taken as a plugin or HTML block when they were the entire line, so with
  plugin parsing off the content was dropped outright. They now fall through to inline
  parsing and produce strikethrough/subscript/superscript. Thanks
  [@santhreal](https://github.com/santhreal) (#200).
- **Org parser: a line that is only `+strikethrough+` is no longer an empty list.**
  The list check matched `-`, `+` or `*` at the start of a line without requiring the
  space that follows a real bullet, so `+gone+` on its own line parsed as an empty list
  and lost the text. A space is now required after the marker. Thanks
  [@santhreal](https://github.com/santhreal) (#201).
- **AsciiDoc parser: `////` opens a block comment instead of commenting out one line.**
  The lexer checked `//` before block delimiters, so `////` was read as a line comment
  and the block's body was parsed as ordinary content — text meant to be hidden appeared
  in the output as paragraphs, and the closing `////` was consumed as another comment.
  `////` is now a delimiter pair whose body becomes a single `Comment` node, dropped
  entirely under `strip_comments`. Thanks [@santhreal](https://github.com/santhreal) (#203).
- **Textile renderer: an empty table no longer crashes the render.** A `Table` with no
  header and no rows appends nothing, so the trailing-newline cleanup indexed an empty
  buffer and raised `IndexError` whenever such a table was the first thing rendered.
  The buffer is checked before indexing. Thanks
  [@santhreal](https://github.com/santhreal) (#205).
- **ODT/ODP renderers: a nested link no longer fails the whole conversion.** ODF forbids
  `<text:a>` inside `<text:a>` and odfpy enforces it, so a `Link` inside a `Link` raised
  `IllegalChild` and aborted the render. This was reachable from ordinary input rather
  than only from a hand-built AST: browsers accept nested `<a>` and the HTML parser
  preserves the nesting, so `all2md page.html --out page.odt` failed outright on any page
  containing one. The inner link is now unwrapped — its text is kept inside the enclosing
  hyperlink and only its own target is dropped. Unwrapping rather than splitting the outer
  link into siblings, which is what a browser does, keeps the surrounding inline flow
  intact and stays correct at any depth, including a link buried under a `Strong` that
  could not be split out without discarding the emphasis (#211).
- **Table cells whose spans overflow or collide no longer crash the render or vanish
  from it.** A `colspan`/`rowspan` wider than the row it sits in is ordinary in
  real-world HTML, but every renderer sized the grid by summing each row's colspans,
  which ignores the columns an earlier `rowspan` already consumes. Cells displaced past
  that width were dropped, and a span reaching into ground another cell held produced an
  impossible merge: DOCX raised ``no `tc` element at grid_offset``, PPTX
  `range contains one or more merged cells`. The fuzzer reported the two crashes, but
  probing the whole matrix found the same geometry in eight renderers — the other six
  silently lost a cell instead, which is worse for being quiet. Grid layout now happens
  once, in `BaseRenderer`, under two rules: a span truncates rather than overlapping,
  and the grid widens rather than dropping a cell. Losing a merge is recoverable, losing
  content is not. DOCX, PPTX, LaTeX, ODT, ODP, Org, RST and PDF all take the shared pass
  (#207, #208).
- **RTF: nested lists no longer crash the round trip, and stop losing their deepest
  items.** The RTF renderer builds a pyth document, and pyth writes one `\ilvl` level
  prefix per *paragraph* inside a list entry — so an entry whose content was a nested
  list got the outer level's prefix and the inner level's prefix on the same output
  paragraph. Reading that back, pyth charges both controls to the preceding paragraph
  and sees a level decrease it never saw a matching increase for, at which point it pops
  the document off its own stack (`IndexError`, #209). Carrying a task status took a
  different path: `List` subclasses `Paragraph` in pyth, so the marker run was inserted
  into the sub-list's content, where only entries belong, and the writer then dispatched
  on the bare string it found there (`KeyError`, #210). Nested lists are now flattened
  before being handed to pyth. That gives up nesting *depth*, which the RTF parser never
  reconstructed anyway — a plain two-item list already read back as two paragraphs — and
  in exchange it fixes a data-loss bug neither issue had noticed: a list three levels
  deep silently dropped its deepest item, because pyth pushed a list for the level
  increase and never re-attached it (#209, #210).

- **`to_ast()` and `from_ast()` now warn about keyword arguments they don't recognise.**
  `to_markdown()` has always warned; the other two dropped unknown kwargs at a
  `logger.debug` call nobody sees. The result looked fine, which is the bad combination:
  `to_ast(content, filename="x.md")` is a natural thing to write, `filename` is not a
  parameter of anything (the real one is `source_format`), so the hint was discarded,
  detection fell through to the *plaintext* parser, and the caller got back a `Document`
  of bare `Paragraph`s — headings, lists and tables all gone, with no error. The same
  applied to any misspelled option name. All three entry points now route through one
  helper, so they cannot drift apart again. Two details worth knowing: the warning
  fires only for names that are not options of *any* format, because a real option that
  this particular format ignores is usually the library's own doing — the CLI packager
  forces `attachment_mode`, the MCP server sets it from server config, and `convert`
  injects its `flavor` shorthand — and blaming the caller for those would be wrong.
  And the existing warning pointed one frame past the caller, landing on `<sys>:0`,
  which made it useless to act on and collapsed every such warning into a single
  dedup entry; it now names the calling line (#273).

- **An HTML comment stays a comment when rendering Markdown.** `comment_mode` defaulted
  to `"blockquote"`, so `<!-- note -->` — valid Markdown, and invisible when rendered —
  came out as a visible `> note`, and an inline comment was glued into the middle of a
  sentence as `[Comment by Reviewer: ...]`. That is a content-fidelity bug rather than a
  formatting preference: the round trip added text a reader can see, and it was not even
  reversible, since the blockquote reads back as a `BlockQuote` node rather than a
  `Comment`. `"html"` is the only mode that is a fixed point, and it is what every other
  renderer already does — each defaults to its own native comment syntax, and textile,
  which offers the identical three choices, already defaulted to `"html"`. Markdown was
  the lone outlier. Found by our own quality gate: it is what blocked adding an
  `mcp-name` registry marker to `README.md`, which dropped the README's round-trip
  fidelity from 97 to 96 and failed the build (#271, #272).

  One visible consequence to know about: converting a DOCX with reviewer comments to
  Markdown now emits `<!-- Comment ... -->` rather than a bracketed `[Comment by ...]`
  glued to the end of the annotated sentence, so the annotations no longer show up in
  the rendered prose. They are still there, and in fact carry more than before — the
  HTML form keeps the author *and* the timestamp, where the visible form dropped the
  timestamp. Pass `comment_mode="blockquote"` (or `--markdown-comment-mode blockquote`)
  to get the old, reader-visible output back; that is the case the previous default was
  chosen for, and it is now opt-in rather than the default for every Markdown document.

## [1.10.1] - 2026-07-27

A maintenance release. Almost all of it is infrastructure — the harnesses this
project already had are now wired to CI as blocking gates — but wiring them up
surfaced one real conversion bug, which is the reason to take the release.

### Added

- **GitHub Action: a conversion-quality gate.** `action.yml` at the repository root
  ships all2md as a reusable action that scores every matched document and fails the
  build when fidelity degrades — the same ratchet this project runs on itself, pointed
  outward. It wraps `roundtrip --fail-under` and `report --fail-under`, and gates on the
  worst score across the matched set.

  ```yaml
  - uses: thomas-villani/all2md@v1.10.1
    with:
      paths: docs/**/*.md
      roundtrip-fail-under: 97
  ```

  It refuses to pass quietly, which is the whole point: a `paths` glob that matches
  nothing, a run with no threshold set, and a document that cannot be converted at all
  are each a failure rather than a silent green. Config errors exit `2`, quality
  failures exit `1`. It also warns when a threshold sits ten or more points below your
  documents' real scores — documents that convert well score 99-100, so a
  threshold that *sounds* strict has enough dead headroom to never fire.

  The action lives in this repository rather than a separate one so `@v1.10.1` installs
  all2md 1.10.1: the gate's verdict is the library's score, so the two versions must not
  drift. See `docs/source/github_action.rst`.

### Fixed

- **Prose containing a `|` is no longer swallowed into a table.** mistune's
  `_process_thead` never checks that the second line of a candidate table is a
  delimiter row — it matches each cell against the three alignment patterns and
  falls back to "no alignment" for anything else — so *any* line with the same
  number of pipe-separated cells as the line above it was accepted as the
  delimiter and then consumed. Two ordinary sentences that each happened to
  contain a pipe became a two-column table, and **the second line was deleted
  outright**. So did two fully-piped rows written without a delimiter, and two
  lines whose pipes sat inside code spans (whose backticks were mangled on the
  way through). A delimiter row is now required, per GFM, which is where the loss
  stops. Found by the new quality-gate action, which scored a table-free
  `CHANGELOG.md` as containing a table — the metric was right and the code was
  wrong (#177).
- CI: **the lint gate could not fail.** `fix = true` in `[tool.ruff]` applies to plain
  `ruff check`, not just `ruff check --fix`, so CI rewrote every auto-fixable violation
  inside the runner and exited 0 — green build, repair discarded with the runner,
  violation still on `main`. Only rules with no auto-fix could ever turn it red. The
  setting is gone and CI passes `--no-fix`; a test pins both (#149).
- Benchmarks: a failed corpus download is no longer cached as an empty result. An empty
  `_index.json` reads back as a valid cache hit, so one transient network failure zeroed
  a source out permanently on any machine that keeps the cache. Found when a DNS blip
  reduced the corpus to 50 documents and the run still exited 0.
- Benchmarks: the two large corpus archives (Enron, ~423 MB; govdocs1, ~250 MB) now get
  a **bounded** retry with backoff. Exhausting it still fails loudly — the retry buys
  tolerance for flakiness, never silence about failure — and a 404 is not retried at all
  (#182).
- Benchmarks: a corpus source that yields **none** of a format its `corpus.toml` entry
  requests now says so, instead of quietly covering a narrower format mix than the
  manifest advertises (#181).
- Tests: `pytest -m unit` works again. `tests/performance/conftest.py` overwrote
  `markexpr` in `pytest_configure`, silently discarding any `-m` — the documented fast
  path collected 7997 tests instead of 3857. CI never noticed because it passes no `-m`.
- Tests: `TestSplitCLIE2E` no longer races under parallel workers. It used a fixed
  directory under the project root, so concurrent xdist workers collided in it and a
  crashed run left the directory behind. Thanks [@rkfshakti](https://github.com/rkfshakti)
  (#185, #187).

### Changed

- **Faster cold start: `import all2md` no longer loads every options module.** The
  `all2md.options` package re-exports lazily (PEP 562) instead of importing all 30-odd
  submodules at package-init time. Because `from all2md.options.base import ...` executes
  that package init first, *any* options import used to cost the whole set — which is how
  a bare `import all2md` ended up loading 31 options modules to reach the two classes
  `all2md/api.py` actually needs. Now 4. Total eagerly-imported `all2md` modules drops
  from 64 to 37. **No API change:** `from all2md.options import PdfOptions` works exactly
  as before, and `dir()` still lists every export.

  Measured on CI (median of six runner VMs, nine samples each): `import all2md`
  **230 ms → 162 ms (−29%)** and `all2md --version` **246 ms → 178 ms (−28%)**. `--help`
  and a small conversion are roughly unchanged, as expected — both build the full parser
  or run the pipeline, so they load the options either way. The win lands on the
  per-invocation path that CLI and agent workflows actually pay.

- CI: the Markdown roundtrip fidelity benchmark (`benchmarks/roundtrip`) now runs as a
  **blocking gate** on every push and PR, and is required before a release. A
  `Markdown -> AST -> Markdown` regression that either oracle can see now fails the
  build instead of waiting to be noticed. Knowingly-accepted failures are declared in
  `EXPECTED_FAILURES` (currently one: raw HTML, which the `html_passthrough_mode="escape"`
  policy makes lossy by design); the gate also fails if such an entry starts passing or
  goes stale, so the list can't decay into a permanent excuse.
- CI: cold start is now guarded on every push and PR, and is required before a release.
  Two complementary gates, because the cost is milliseconds but the cause is an import
  graph: `tests/unit/test_eager_imports.py` pins the exact set of modules a bare
  `import all2md` pulls in (deterministic, cannot flake), and a `Cold Start Gate` job
  compares wall-clock timings against `benchmarks/startup_baseline.json` with a 20%
  tolerance. An unrecorded *speedup* also fails, so the baseline can't drift into
  describing code that no longer exists. The timing gate judges each scenario twice —
  raw milliseconds and milliseconds relative to the same run's bare interpreter — and
  goes red only when both agree, which is what separates a real regression from a
  runner that landed on a faster or slower CPU class.
- CI: a weekly `Corpus Fidelity Gate` (also on dispatch) converts the corpus benchmark's
  reproducible half and compares the **failure set** — which documents fail, by name —
  against `benchmarks/corpus/corpus_baseline.json`. Only the two sources whose sample is
  fixed across cold runs are gated; arxiv and POI resolve against upstream state that
  moves, so a baseline would report document-mix churn as a regression. The recorded
  baseline converts 100/100 gated documents, so its accepted-failure list is empty. A
  short corpus is also a failure, which is what caught the download bug above.
- CI: a `Format Benchmarks` job converts the small per-format fixtures across the dozen
  formats the corpus gate cannot reach (it covers PDF and email only). It gates on
  **conversion, not on time**: these fixtures run in 5–885 ms, and gating a 5 ms
  measurement needs a variance study on these runners first. Timings are recorded to an
  artifact, which is what such a study would be built from.
- `tests/performance` is kept but disarmed. Its seven absolute ceilings had 106×–1170×
  headroom on CI and its other seventeen assertions were `mean_time > 0`, true by
  construction — so nothing there could ever have failed, and nothing had ever run it,
  because a bare `pytest tests/` deselects `benchmark`. What is checked now is that every
  format still converts to something non-empty: deterministic, and unable to flake.
- Docs: `performance.rst` no longer reports throughput figures that came from no harness.
  The old table gave pages/sec, a unit the benchmarks have never produced, beside one row
  in MB/sec — measured and invented numbers side by side, which launders the invented
  ones. They are replaced by figures that name their source, and by the advice to measure
  your own corpus. It also documented PubMed Central as a live corpus source with runnable
  commands, though `[sources.pmc]` is commented out, and described the Apache POI sample
  as stable when `ref = trunk` is a moving branch. Adds the startup-cost section the page
  never had (#180).
- CI: bumped `actions/setup-python` 6 → 7 and `actions/download-artifact` 7 → 8 (#188,
  #189). Created the `dependencies`, `github-actions` and `python` labels that
  `dependabot.yml` had always referenced but that never existed on the repository, so
  Dependabot could not apply them.

## [1.10.0] - 2026-07-24

### Added

- **`insert_mode` Markdown renderer option** (`--markdown-insert-mode`): how to render
  insertions — `markdown` (`^^text^^`, the default, which round-trips), `html`
  (`<ins>`), or `ignore` (#113).

### Fixed

- **OCR'd PDF pages with links no longer crash conversion.** OCR-synthesized text
  spans omitted the `bbox` key that every real PyMuPDF span carries. On a page
  that was OCR'd *and* held a link annotation (common in signed documents), link
  resolution read `span["bbox"]` and aborted the whole file with
  `KeyError('bbox')`. OCR spans now carry the page-rect bbox, so link resolution
  runs normally (and a page-sized span never spuriously matches a small link).

- **Markdown tables with ragged rows no longer vanish.** mistune rejects any body
  row whose cell count differs from the header's, and then discards the *entire*
  table and re-emits it as a literal paragraph — so one row with a missing or extra
  `|` silently cost the whole table on the way to DOCX, PDF, ODT and every other
  format. The table rule is now GFM-compliant: short rows are padded with empty
  cells and cells past the header width are dropped, matching how GitHub renders
  the same source. Applies to tables nested in list items and blockquotes too.
  A header/delimiter width mismatch still correctly means "not a table."

- **Binary renderers: soft line breaks render as spaces, not hard breaks.** The
  DOCX, PDF, PPTX, ODT, ODP, RTF and CSV renderers rendered soft breaks (plain
  newlines inside a Markdown paragraph) as hard line breaks, so any hard-wrapped
  Markdown source produced output with a visible line break at every wrap point —
  214 stray breaks in one real-world memo. Soft breaks now render as a space,
  matching the text renderers (HTML, LaTeX, RST, …) and CommonMark semantics;
  hard breaks are unchanged.

- **INI renderer: `DEFAULT` section no longer fails to render.** `configparser`
  reserves `DEFAULT`, so `add_section("DEFAULT")` raises `ValueError` — which meant
  any document whose keys landed in the default section (orphan key/value lists with
  no heading, or a heading literally named `DEFAULT`) aborted the whole conversion
  with a `RenderingError`. Keys are now set on the parser directly for that section.
  Thanks [@santhreal](https://github.com/santhreal) (#116).
- **Org renderer: table header separators now end with a newline.** The header rule
  and the first body row were emitted glued together (`|---|---|| 1 | 2 |`), which
  is not a valid Org table and loses every body cell when re-parsed. Thanks
  [@santhreal](https://github.com/santhreal) (#117).
- **CSV renderer: line breaks inside table cells survive export.** `LineBreak` nodes
  and `<br>` HTML inlines were dropped when flattening a cell to text, silently
  joining the two lines. They now emit a newline, which the CSV writer quotes.
  Thanks [@santhreal](https://github.com/santhreal) (#118).
- **DokuWiki renderer: empty list items keep their bullet.** An empty `ListItem`
  produced no output at all, so `- a` / `-` / `- c` rendered as two bullets instead
  of three and shifted the list. Matches the Markdown/MediaWiki/AsciiDoc/RST
  renderers, which already preserve the blank bullet. Thanks
  [@santhreal](https://github.com/santhreal) (#119).
- **RTF renderer: lists nested in block quotes and definitions no longer crash.**
  pyth's `List` subclasses `Paragraph`, so prefixing a paragraph rewrapped a nested
  list as `Paragraph(content=[ListEntry…])` and raised `TypeError` — any Markdown
  with a list inside a block quote failed to convert. Thanks
  [@santhreal](https://github.com/santhreal) (#122).
- **AsciiDoc parser: escaped braces in an attribute-ref shape no longer hang.**
  Input as small as `{\{}` spun forever: escape preprocessing left a `{…}` shape, the
  combined inline pattern matched at the cursor, every handler declined, and the
  fallback advanced by zero. An unclaimed match is now consumed as literal text.
  Thanks [@santhreal](https://github.com/santhreal) (#123).
- **AsciiDoc parser: cross-reference targets restore their escapes.** `<<id>>` and
  `<<id,text>>` skipped escape postprocessing that the sibling `link:` branch already
  did, leaking internal placeholders into the URL and link text. Thanks
  [@santhreal](https://github.com/santhreal) (#124).
- **AsciiDoc parser: column spans survive a space after the pipe.** The span regex ran
  against the stripped cell but sliced the unstripped one, so `| 2+| spans two` left a
  stray `+` cell and split the row wrong. Thanks
  [@santhreal](https://github.com/santhreal) (#130).
- **AsciiDoc renderer: merged table cells keep their spans.** `colspan`/`rowspan` were
  dropped entirely, so an HTML table with merged cells lost its structure on
  conversion even though the AsciiDoc parser already understood `2+|`, `.3+|`, and
  `2.3+|`. A leading cell's spec replaces the row-opening `|`, since a spec binds to
  the cell after the pipe it precedes. Thanks
  [@santhreal](https://github.com/santhreal) (#131).
- **MediaWiki parser: literal pipes in table cells survive.** Cell-attribute stripping
  matched any cell whose text merely contained a `|`, so `pipe: a|b` became `b` and
  `[[Target|label]]` lost its target. A leading segment is now treated as attributes
  only when it contains `=`. Thanks [@santhreal](https://github.com/santhreal) (#125).
- **MediaWiki parser: table captions are read from `|+` lines.** `|+` was skipped
  outright, so `Table.caption` was always `None` and real wikitable captions were lost
  on parse and round-trip even though the renderer already emitted them. Thanks
  [@santhreal](https://github.com/santhreal) (#132).
- **MediaWiki renderer: table captions stay on one line.** A caption containing a
  newline (common from HTML `<caption>`) split across lines, which is invalid
  wikitable markup and dropped the remainder of the caption. Thanks
  [@santhreal](https://github.com/santhreal) (#129).
- **DokuWiki renderer: table column spans are emitted.** `TableCell.colspan` was
  ignored, so merged columns were lost; DokuWiki expresses a span with empty
  continuation cells (`| Wide || Tall |`). Thanks
  [@santhreal](https://github.com/santhreal) (#127).
- **Textile renderer: block children of a list item are separated properly.** Children
  were joined with a single space, so a table after a list item's lead paragraph
  became `* intro |_.H|` — ordinary text to Textile, and the table vanished on
  round-trip. Thanks [@santhreal](https://github.com/santhreal) (#126).
- **AST serialization: `Comment`, `CommentInline`, and `Mark` nodes are supported.**
  The dispatch tables had no entries for them, so serializing any document containing
  a Markdown HTML comment, `==mark==`, an AsciiDoc `//` comment, or an RST `..`
  comment raised `ValueError: Unknown node type for serialization`. Thanks
  [@santhreal](https://github.com/santhreal) (#128).
- **HTML parser: `<ins>` is no longer silently dropped.** It was listed as an inline
  element but had no handler, so it fell through to the generic unwrapping and lost
  its markup entirely — the counterpart `<del>` has always mapped to `Strikethrough`.
  It now parses to an `Underline` node with `semantic="insert"`. This also recovers
  Textile's `+inserted+`, which python-textile renders as `<ins>` and which therefore
  used to arrive as unmarked plain text (#113).
- **Markdown parser: `<u>` and `<ins>` survive a Markdown round trip.** They came back
  as raw `HTMLInline`, which the default `html_passthrough_mode="escape"` then turned
  into `&lt;u&gt;` on the next render. Both tags are now read back into `Underline`
  nodes, so they round-trip losslessly. Tags carrying attributes, and unmatched or
  stray tags, are still passed through untouched rather than guessed at. The remaining
  inline tags (`<del>`, `<sup>`, `<sub>`, `<mark>`) still self-escape (#113).
- **JSON and YAML renderers: duplicate table column names keep their values.** Header
  text was mapped straight to dict keys, so a table with two `tag` columns kept only the
  last cell of each row. Repeats are now suffixed (`tag`, `tag_2`) in both renderers.
  Thanks [@santhreal](https://github.com/santhreal) (#137).
- **LaTeX parser: section titles are read from the right argument.** pylatexenc gives
  sectioning macros the argspec `*[{`, and the parser took slot 0 — the `*` marker —
  as the title. `\section*{Introduction}` produced `# *`, and because slot 0 is empty
  for unstarred sections too, *every* heading fell through to a regex fallback that
  lost inline markup (`\section{Hello \textbf{World}}` gave `# Hello \textbf\{World`).
  Thanks [@santhreal](https://github.com/santhreal) (#138).
- **LaTeX parser: `\hline` no longer leaks into table cell text.** Rule macros inside
  `tabular` were converted as ordinary content, so a cell rendered as `\hline c`.
  Thanks [@santhreal](https://github.com/santhreal) (#143).
- **LaTeX parser: `itemize`/`enumerate` items keep their text.** Only braced arguments
  on `\item` were read, but a LaTeX item body is the *sibling* nodes up to the next
  `\item` — so every bullet was empty and lists vanished from the output entirely.
  Item bodies are now collected from siblings, nested lists stay nested instead of
  being flattened away, and the source newline/indent after `\item` is trimmed without
  disturbing spacing around inline markup. Thanks
  [@santhreal](https://github.com/santhreal) (#142).
- **LaTeX parser: `\chapter` maps to a heading.** Only `section` through
  `subparagraph` were routed to the sectioning handler, so with the default
  `parse_custom_commands=False` every chapter of a book- or report-class document was
  dropped. Thanks [@santhreal](https://github.com/santhreal) (#144).
- **LaTeX parser: `\paragraph{...}` titles are parsed as titles.** Default pylatexenc
  has no macro spec for `\paragraph`, so the title stayed a sibling group and emitted
  an empty level-4 heading followed by loose text (`#### \n\nTitle`) — which broke
  round-trips, since the LaTeX renderer emits `\paragraph{...}` for level-4 headings.
  Inline markup in those titles now survives too. Thanks
  [@santhreal](https://github.com/santhreal) (#145).
- **HTML parser: `<tr>` elements with no cells are skipped.** An empty row became a
  zero-column header, rendering as invalid GFM (`|  |` over `||`) and corrupting any
  table that followed it. A row with an empty `<td>` is still preserved. Thanks
  [@santhreal](https://github.com/santhreal) (#146).
- **Org parser: marker-only headlines are no longer dropped.** orgparse reports `* TODO`
  as an empty heading with `todo='TODO'`, and the parser discarded any headline whose
  text was empty — losing the headline and reparenting its body. The marker stays in
  metadata rather than the title, so `* TODO` round-trips as itself instead of
  `* TODO TODO`. A priority-only headline (`* [#A]`) is kept the same way. Thanks
  [@santhreal](https://github.com/santhreal) (#147).
- **Org parser: headlines with more than six stars no longer crash.** Org allows any
  star depth, but `Heading` accepts levels 1-6, so `******* Deep` raised on parse. The
  level is now clamped at 6, matching the HTML and CHM parsers. Thanks
  [@santhreal](https://github.com/santhreal).
- **CSV renderer: inline code, inline math and image alt text survive export.** `Code`,
  `MathInline` and `Image` leaves were skipped when flattening a cell to text, so a cell
  holding `` `code` `` or an image came out as an empty field. Thanks
  [@santhreal](https://github.com/santhreal).
- **MediaWiki parser: empty list items keep their bullet.** A bare `*` or `#` line
  produced no item at all, so the list came back short and every following item shifted
  up a position. Matches the DokuWiki renderer fix above. Thanks
  [@santhreal](https://github.com/santhreal).
- **MediaWiki parser: attributes are stripped from `|+` table captions.** Cell
  attributes were already handled for `|` cells, but `|+ style="..." | Caption` kept the
  whole attribute segment in the caption text. Thanks
  [@santhreal](https://github.com/santhreal).
- **BBCode parser: empty `[*]` items keep their bullet.** Same shape as the MediaWiki
  fix — an empty item was skipped, shortening the list and shifting the items after it.
  The segment before the first `[*]` is still correctly not an item. Thanks
  [@santhreal](https://github.com/santhreal).
- **BBCode parser: `[color]`, `[size]` and `[font]` no longer flatten their contents.**
  These tags have no Markdown equivalent, so they are stripped — but the strip discarded
  any markup nested inside them, and `[color=red]see [b]this[/b][/color]` lost its bold.
  The inner content is now parsed and spliced in place of the tag. Thanks
  [@santhreal](https://github.com/santhreal).
- **FB2 parser: notes-body section titles are kept.** The first heading of a notes body
  was dropped unconditionally to avoid duplicating the "Notes" heading, so a notes body
  with no body-level `<title>` — or with an empty `<title>` placeholder — silently lost
  its first footnote heading. The leading heading is now dropped only when a body-level
  `<title>` actually produced one. Thanks [@santhreal](https://github.com/santhreal).
- **FB2 parser: `<cite>` is converted as a block quote.** It was flattened into a plain
  paragraph while its structural twin `<epigraph>` became a quote, so a citation's block
  children collapsed into inline text. Both now take the epigraph path. Thanks
  [@santhreal](https://github.com/santhreal).

### Changed

- **`^^text^^` and underline are now distinct in the AST.** `^^` is pymdownx's
  *insert* extension, not underline, but both parsed to the same `Underline` node, so
  an insertion could not render as `<ins>` and a genuine underline emitted insert
  syntax. `Underline` gained a `semantic: Literal["underline", "insert"]`
  discriminator (default `"underline"`, omitted from serialized output when default,
  so existing JSON is unaffected). The HTML renderer emits `<ins>` for insert and
  `<u>` for underline (#113).
- **`underline_mode` now defaults to `"html"` (`<u>`) instead of `"markdown"`
  (`^^text^^`).** Markdown has no underline syntax of its own, and `^^` means insert;
  `<u>` now round-trips losslessly thanks to the parser fix above. Set
  `underline_mode="markdown"` to keep the pre-1.10 spelling (#113).
- CI: bumped `actions/setup-python` 6 → 7 and `actions/setup-node` 6 → 7 (#120, #121).

### Security

- **Relocked `torch` 2.12.1 → 2.13.0** (GHSA-rrmf-rvhw-rf47 / CVE-2025-3000, memory
  corruption in `torch.jit.script`), pulling `torchvision` 0.27.1 → 0.28.0. torch reaches
  us only through the `ocr-easyocr` and `search` extras and all2md never calls
  `torch.jit.script`, so practical exposure was nil — but the lock pinned a vulnerable
  range for anyone installing those extras.
- **Relocked `setuptools` 81.0.0 → 83.0.0** (GHSA-h35f-9h28-mq5c / CVE-2026-59890,
  `MANIFEST.in` exclusions bypassable via a Unicode normalization collision on
  macOS APFS/HFS+). Transitive via torch only; all2md builds with hatchling.

## [1.9.0] - 2026-07-15

### Added

- **Conversion optimizer (`all2md optimize`).** Converts a document many times under
  different converter settings and reports the ones that recover the most well-formed
  structure — emitted both as a runnable command and as a `.all2md.toml` snippet.
  Built for the documents that need it most (the gnarly PDF with no known-good output
  to diff against), so the objective is reference-free — and it is deliberately
  neither of the two existing scores. The **confidence** score is a saturating
  breakage detector: on anything not visibly broken it pins to `100` regardless of
  settings, so it has no gradient to search (measured: 16 option combinations on a
  two-column PDF produced *one* distinct confidence score while the parsed AST
  produced *four* distinct outcomes). The **round-trip** score measures the renderer,
  not the parser — a garbled table round-trips through Markdown perfectly. So
  `all2md.optimize` scores the parsed AST directly.

  **Body text gates the score rather than contributing to it.** Losing a paragraph is
  data loss; leaving a running header in is an annoyance, and the two are not
  interchangeable at any exchange rate — so a candidate's body-text retention
  *multiplies* its fitness (cubed), and no amount of tidiness buys back deleted
  content. The weighted dimensions are the ones that are genuinely tradeable: tables
  (scored as quality-weighted *recall* — filled cells discounted by shape regularity,
  so a hallucinated table earns almost nothing while a missed real one still costs its
  cells), structure, and cleanliness (how much repeated furniture the setting left
  behind, where furniture is content that repeats across a substantial fraction of the
  document's pages).

  The search is cheap by construction — the named presets first, then coordinate
  descent, which costs `sum(len(values))` conversions instead of a full grid's
  `prod(len(values))`. It is still tens of full conversions, though, and a PDF page
  costs about a second to parse, so `--sample-pages` tunes against a slice of a long
  document and `--cache` makes repeat runs nearly free (18.5s → 0.3s warm, on a
  31-candidate run); the command warns up front when it is about to tune a whole
  document. Available from Python as `all2md.optimize_options(source, ...)` (with
  `optimizable_formats()`), and from the command line as `all2md optimize <file>`
  (`--rounds`, `--sample-pages`, `--no-presets`, `--top`, `--out`, `--json`). Tunable
  formats: `pdf`, `html`, `docx`. The reported fitness ranks candidates *against each
  other* and is not an absolute quality score — `all2md report` and `all2md roundtrip`
  remain the scores for that.
- **Round-trip fidelity scoring (`all2md roundtrip`).** Converts a document to
  another format, parses it straight back, and scores the structure that
  survived. Unlike the confidence report this comparison has a ground truth —
  the source document itself — so a lossless round trip scores exactly `100` and
  anything less is a concrete, itemized loss. Five dimensions are scored against
  independent alignments and combined: `structure` (0.40 — heading levels, list
  nesting, table placement), `text` (0.30 — the document-wide word stream),
  `inline` (0.15), `tables` (0.10) and `references` (0.05); dimensions the source
  does not exercise are dropped and the rest renormalized, so a document with no
  tables is neither rewarded nor punished for the tables it lacks. Alongside the
  score the report lists concrete `StructuralDelta` incidents ("heading(h1) ->
  paragraph", "table 1: 4x3 -> 4x2", "3 of 229 words") so a low score is
  actionable. Tight/loose list items and nested-paragraph artifacts are
  normalized away, so format-legal spelling differences do not read as loss.
  Available from Python as `all2md.roundtrip_report(source, via=...)` (with
  `roundtrippable_formats()` listing the 24 valid `via` formats) and from the
  command line as `all2md roundtrip <file>` (aligned card by default, `--via` to
  pick the intermediate format, `--json`, `--fail-under SCORE` as a CI gate,
  `--max-deltas N`, `--format` to override source detection for stdin). The score
  responds to converter options, which is what makes it usable as the fitness
  function for the planned `all2md optimize`.
- **Conversion confidence report ("quality card").** Every conversion now
  attaches a reference-free `ConfidenceReport` to `Document.metadata['confidence']`
  — a `0-100` `score`, a `high`/`medium`/`low` `band`, the signals behind it, and
  the discrete degraded-content incidents the converter recorded — surfacing
  sanity signals converters previously computed and threw away. PDF reports
  meaningful-text density (`chars_per_page`), OCR reliance (`ocr_page_fraction`),
  detected/rejected table counts (each rejected non-tabular region is recorded
  with its reason), and running-heading demotions; DOCX reports table/image
  counts and flags silently-dropped embedded objects, charts, and SmartArt. The
  single `score` doubles as an optimizer fitness function (no ground-truth needed).
  Read it programmatically with `all2md.confidence_report(source)` or from the
  command line with the new `all2md report <file>` verb (aligned pretty card by
  default, `--json` for machine use, `--fail-under SCORE` as a CI gate). Any
  parser can contribute incidents via `BaseParser._record_degraded`; container
  formats (`zip`, archives) already flag members that could not be parsed.
- **Opt-in conversion cache (`--cache`).** `grep`, `search`, `chunk`, `view`,
  `report`, `roundtrip` and `optimize` all take a `--cache` flag (and
  `--cache-dir DIR`) that stashes parsed documents on
  disk so repeated runs over unchanged files skip the expensive parse step. The
  cache is keyed by a fingerprint over the source file (path + size + mtime), the
  resolved format and parser options, and the all2md version + AST schema — so a
  changed file, changed options, or a version bump all miss cleanly rather than
  serving a stale AST. Off by default; also enable globally with `ALL2MD_CACHE=1`,
  and point it anywhere with `ALL2MD_CACHE_DIR` (defaults to the per-OS user cache
  directory via `platformdirs`). Exposed programmatically as
  `all2md.conversion_cache.use_conversion_cache(...)`, which transparently caches
  every `to_ast()` call made inside the context.
- **DOCX run-level character styles round-trip.** Named character styles on runs
  ("Intense Emphasis", "Quote Char", a custom style, …) are now captured on the
  AST inline node's `metadata['source_style']` and re-applied when rendering back
  to DOCX with a template — the run-level analog of the existing paragraph
  `source_style` handling. This preserves run styling across a DOCX → AST → DOCX
  round-trip (and combines with direct bold/italic). Character styles have no
  Markdown representation, so the name rides only the AST and is dropped on
  Markdown serialization; without a template that defines the style, application
  falls through silently, so default output is unchanged.

### Fixed

- **Markdown: footnotes round-trip as Markdown under the default flavor.** A footnote
  reference and its definition rendered to raw HTML on the default flavor, which the
  default `html_passthrough` policy then escaped on the next pass — so a footnote did
  not survive a `markdown → markdown` round trip. Footnotes now render in Markdown
  syntax by default and round-trip intact.
- **Markdown: inline marks, superscript and subscript are flavor-aware and round-trip
  by default.** Highlight (`==text==`), superscript (`^text^`) and subscript (`~text~`)
  defaulted to HTML tags that the default passthrough policy escaped on reparse. They
  now default to the roundtrip-safe Markdown spelling (flavors that support the syntax
  natively emit it directly); set the corresponding `*_mode` option to `html` for
  wider display support.
- **Markdown: underline (`^^text^^`) and non-GFM strikethrough round-trip instead of
  self-escaping.** Underline rendered `<u>…</u>` by default and the `<del>` fallback
  for flavors without `~~` did the same, both of which the default passthrough policy
  escaped to `&lt;u&gt;…` on the next pass. Underline now defaults to the pymdownx
  `^^text^^` insert spelling (the old `"markdown"` mode emitted `__…__`, which every
  flavor parses as **bold**, silently losing the underline); strikethrough on a flavor
  without `~~` now emits `~~` by default. Explicit `html` still opts into the tags.
- **Markdown: inline `$$…$$` display math is kept, not dropped.** An inline `$$…$$`
  span was silently discarded instead of being preserved as display math.
- **Markdown: a list survives an admonition that degrades to a labelled quote.** When
  an admonition inside a list item degraded to a labelled block quote, the surrounding
  list was broken apart; it now stays intact.
- **PDF: prose from *every* rejected table is preserved, not just degenerate grids.**
  Text inside a detected table's bbox is stripped from the ordinary text stream before
  the table is validated, so a rejection path that returned `None` deleted that text.
  A prior fix covered only degenerate (1×N / N×1) grids; the oversized-grid,
  mostly-empty, uniform-cell and dot-leader-TOC rejections still dropped a
  sparse-but-real table (a financial statement, a form) or a table of contents. All
  four now demote the region to a paragraph.
- **Round-trip scoring counts code, math and raw-HTML block content.** `CodeBlock`,
  `MathBlock`, `HTMLBlock` and their inline siblings keep their payload in a plain
  string with no `Text` children, so the text dimension never compared it — a round
  trip that dropped or mangled an entire code block scored a false `100`. Their content
  (and image alt text) is now part of the comparison.
- **Confidence: conversions with no quality instrumentation report `not_assessed`,
  not a false `high`.** Formats that emit no scored signals and no degraded events
  (docx, pptx, html) scored a vacuous `100/HIGH`, so a mangled `.docx` read as verified
  clean. Such a report is now banded `not_assessed`; the numeric score is unchanged.
- **DOCX: title-promotion inversion clamps heading levels at 6.** Demoting the headings
  after a leading title used an unbounded `level += 1`, pushing an H6 to an out-of-spec
  level 7 that serialization and the round-trip scorer saw. It is now clamped, mirroring
  the forward transform's bottom clamp.
- **`all2md optimize` searches only valid `figures_parsing` / `details_parsing` values.**
  The HTML search space listed values (`figure`, `image`, `details`, `content`) that no
  parser accepts; they were silently no-ops and could be written into a recommended
  `.all2md.toml`. Replaced with valid choices, guarded by a test.
- **Markdown: multi-paragraph and multi-line list items round-trip without collapsing.**
  Three problems in the same surface conspired to flatten lists on a Markdown round trip:

  *Loose lists were read as tight.* mistune 3.x carries the loose/tight flag on the list
  token itself, not in `attrs`; reading it only from `attrs` marked every list tight, so the
  renderer dropped the blank lines that separate a loose item's paragraphs and they merged
  into one on reparse.

  *Continuation lines were emitted at column zero.* A list item whose content wrapped across
  several lines (soft-wrapped source, or a multi-paragraph item) indented only its first line;
  every continuation went to the margin, where it reparses as a lazy continuation that
  collapses the wrapped lines together — or, when a nested block landed there, breaks the item
  apart. Code blocks and block quotes inside a list item had the same flaw and could escape to
  column zero as siblings of the list. Continuation lines, and nested code/quote blocks, now
  carry the item's indentation.

  *A nested list as an item's first child double-indented.* The first-child render path
  cleared the indent stacks but left the in-list flag set, so a nested list added its own
  indent level on top of the marker — rendering `1. - x` as `1.     - x`. It now renders flush
  and is shifted to the marker's content column like any other continuation.

  A task checkbox (`[ ] `) is treated as first-line content rather than marker width, so
  continuations align to the list marker and don't over-indent into an accidental code block.
  Net effect: a document like a nested ordered/task list with wrapped prose now survives
  `markdown → markdown` unchanged (idempotent), where before it flattened onto single lines.
- **DOCX: inline code and block quotes survive the Markdown round trip.** Two independent
  renderer/parser asymmetries on the `md → docx → md` path, both filed as #71:

  *Inline code was dropped.* The renderer emitted a `` `code` `` run with a monospace font
  but no named character style, so the parser — which recovers inline styling from run
  *styles*, not fonts — had nothing to key on, and `` `inline code` `` came back as plain
  `inline code`. The renderer now tags inline-code runs with a `Verbatim Char` character
  style (matching pandoc's name; created on demand and only when `use_styles` is on), and the
  parser maps that style back to a `Code` node. Recognized style names are configurable via
  the new `code_char_style_names` DOCX parser option.

  *A block quote came back as a bullet list.* The renderer wrote the quoted paragraph as a
  `Normal` paragraph with a left indent, and the parser read that indent as list nesting — so
  `> a quoted line` silently became `* a quoted line`, which looks intentional and is arguably
  worse than dropping it. The renderer now applies Word's built-in `Quote` paragraph style
  (which also makes the generated document look right in Word) and, for a single level, no
  longer sets a bare indent that the parser would misread; the parser maps `Quote` /
  `Intense Quote` back to a `BlockQuote`, coalescing adjacent quote paragraphs into one quote.
  Recognized style names are configurable via the new `quote_style_names` DOCX parser option.

  Together these take `all2md roundtrip … --via docx` on a document with inline code and a
  quote from `structure: 33 / inline: 0` to `100 / 100`. Both recoveries require styles
  (`use_styles=True`, the default); with styles disabled the render still falls back to
  font-and-indent as before.
- **DOCX: a document title survives the Markdown round trip.** Rendering to DOCX applies
  `TitlePromotionTransform` — a leading `# H1` becomes Word's **Title** style and every
  following heading is promoted one level (H2 → "Heading 1") so the document reads correctly
  in Word. The parser had no inverse: it mapped the `Title` style to a plain paragraph and
  left the promoted headings where they were, so `# Title` / `## Section` came back as body
  text plus `# Section` — the title silently demoted to prose and every heading shifted up a
  level (`all2md roundtrip … --via docx` scored `structure: 67`). The parser now maps Word's
  `Title` back to `Heading(level=1, is_title=True)` and, when that title leads the document,
  demotes the following headings one level to undo the promotion — making the transform
  exactly invertible (`structure: 100`) while keeping the nice-looking Word output. Word's
  `Title` is semantically the document title, so this also gives natively-authored Word
  documents a sensible outline (Title → `#`, its Heading 1 → `##`).
- **HTML: loose list items no longer grow a paragraph-inside-a-paragraph.** A *loose* item —
  one whose `<li>` already holds a block, `<li><p>x</p></li>` — was parsed to
  `ListItem > Paragraph > Paragraph > Text`, because `_process_list_item_to_ast` wrapped every
  item's content in a freshly synthesized `Paragraph` whether or not that content was already a
  block. No format represents a paragraph nested directly in a paragraph, so the inner node was
  pure artifact: a consumer walking the AST saw a different `ListItem` shape depending on how the
  source HTML happened to be written, and — because our own HTML renderer emits `<li><p>…</p></li>`
  — an `html → html` round trip accreted one extra `Paragraph` per item on every pass. The parser
  now adopts a `<li>`'s block children directly and only synthesizes a wrapping `Paragraph` for
  loose inline runs, so `<li><p>x</p></li>` and `<li>x</li>` produce the identical AST and the
  round trip is stable.
- **String page ranges select the pages you asked for.** `validate_page_range()` converted
  1-based page numbers to 0-based **twice** on the string path: `parse_page_ranges()` already
  returns 0-based indices, and the result was then decremented again. So every string range
  was wrong — one including page 1 (`pages="1-3"`) raised `Invalid page number: 0`, and every
  other one *silently returned the wrong pages*, shifted by one: `PdfOptions(pages="2")` gave
  you page 1. The list form (`pages=[2]`) was correct, and the tests only ever exercised
  lists, so nothing caught it. The string path now returns the already-0-based parse directly.

  Two adjacent failures went with it. **The CLI could not express the ranges the option
  documents:** `--pdf-pages 1-3` was rejected with "Expected comma-separated integers",
  because the builder resolved `pages: list[int] | str | None` to just `list[int]` — it takes
  the first non-`None` member of a union — and ignored the field's own `"type": str` metadata,
  which only `int` and `float` were honored. An explicit metadata type now overrides inference,
  so the page spec reaches the converter verbatim. (`--pdf-pages` is the only option in the
  library whose declared metadata type differs from its annotation, so nothing else changes.
  `--save-config` now records the spec as written — `"pdf.pages": "1-3"` — and configs
  carrying the older list form still load.) And **a range that selected nothing converted the
  whole document**: `pages="99"` on a 10-page PDF parsed to an empty selection, which
  `pdf.py` read as "no selection, use every page". It now raises.
- **HTML: tables no longer vanish inside `<figure>` or inline layout wrappers.** On a real
  arXiv paper (LaTeXML output), **13 tables / 150 rows / 794 cells parsed to 3 empty tables
  and not a single row**. The captions survived, so the output still looked plausible. Two
  independent defects, either of which was enough to lose every table in the document:

  `<figure>` was special-cased to images — `_process_figure_to_ast` looked for a
  `<figcaption>` and an `<img>` and built its result from those two alone, so any other child
  (a `<table>`, a `<pre>`, a `<video>`) was never visited. With a caption present it returned
  a `BlockQuote` holding only the caption; with neither image nor caption it returned `None`
  and dropped the figure whole. A figure is a *container that carries a caption* — HTML5
  recommends it for captioning tables and code listings too — so its content now goes through
  the normal block dispatch, whatever that content happens to be.

  Separately, **a block element inside an inline element was discarded outright**. An inline
  context has nowhere to put a block, so `_process_children_to_inline` skipped it behind a
  `logger.debug` whose message said this "should not happen with proper block/inline
  separation". It happens constantly: LaTeXML scales an oversized table by wrapping it in
  `<span class="ltx_transformed_inner" style="transform:scale(0.7)">`, and a `<table>` inside
  a `<span>` was lost — figure or no figure. An inline element wrapping block content is a
  layout wrapper, not inline content, and is now processed as a block container. Where a
  block genuinely cannot be kept (`<a><div>…</div></a>`, since a link cannot hold a block),
  the drop is now recorded as a degraded-content incident instead of being silent, so
  `all2md report` can see it.

  The same paper now parses to **13 tables, 150 rows, 794 cells** — every row and cell in the
  source. Four of the six documented `figures_parsing` modes were also unimplemented and fell
  through to the blockquote branch: `skip` did not skip, `paragraph` returned a blockquote,
  and `caption_only` kept the image. All six now behave as documented, and
  `image_with_caption` no longer drops a caption it cannot fold into the image's alt text.
- **`all2md optimize` no longer recommends breaking words in half.** The objective's text
  signal was a count of whitespace-separated tokens, which *rewards* a parse that fragments
  words — chop one word into two and the document appears to contain more text. When
  `merge_hyphenated_words` began working on native-text PDFs (it was previously a silent
  no-op), the optimizer immediately found this: repairing `hyphen-` + `ation` into
  `hyphenation` joins two tokens into one and so read as *losing a word*, and it recommended
  disabling the repair on **17 of 17** real papers. Judged against the publisher's HTML
  rendering, that advice made every one of them measurably worse (mean −0.03, worst −0.066).
  Word counts now go through `content_tokens()`, which rejoins hyphen-broken tokens and drops
  hyphens, so a fragmented parse and a clean one produce an *identical* count and the metric
  cannot have a preference. This is the third time this exploit surfaced (previously via
  `consolidate_inline_formatting`, where "hello" was counted as "hel" + "lo"); fixing the
  metric rather than the setting closes the whole class.

  Relatedly, `KNOBS` is now guarded by `FORBIDDEN_KNOBS`, because two categories of setting
  look tunable and are not. **Correctness settings** (`merge_hyphenated_words`,
  `consolidate_inline_formatting`) have one right value — there is no document for which the
  broken word is the better answer, so there is nothing to search. **Content-inclusion
  preferences** (`include_comments`) change *what the user asked for* rather than how well it
  was extracted; the objective rewards recovering more content and comments are words, so it
  would have recommended `include_comments=True` on essentially every DOCX — advice that
  leaks reviewer comments the author never meant to publish.
- **`auto_trim_headers_footers` now removes running headers and footers.** It largely
  did not. Three defects compounded, and each was hidden by the optional `pdf_layout`
  extra, which labels headers and footers directly — so on a development machine with
  the extra installed the feature looked fine, while a stock install got almost nothing.
  (1) Candidates were keyed on their **exact text**, so `Page 1 of 12` and `Page 2 of 12`
  looked like two unrelated blocks, neither ever repeated, and a footer carrying a page
  number — very nearly every running footer there is — could never be detected at all.
  Digit runs are now collapsed when keying, so a running footer is recognized as one.
  (2) Detection refused to run on documents with fewer than **three pages**, making the
  option a silent no-op on every two-page document; two pages are enough to show
  repetition. (3) The zone filter dropped any block that *began* inside the header zone,
  rather than one that lies **entirely** within it — so a body paragraph starting a few
  points below the running head was deleted in full, taking the rest of the page with it.
  On a real FCC filing whose body opened 4pt under the header, the opening paragraph of
  every page was destroyed. Furniture is always fully contained in the zone (the zone is
  derived from furniture's own far edge); body text merely pokes into it.

  Because collapsing digits makes `Section 1` and `Section 2` key alike, a candidate must
  now also **hold still**: real furniture is anchored to the page, whereas a heading that
  merely recurs is anchored to the text flow and lands somewhere different on each page.
  Verified against arXiv's HTML rendering of 29 papers as an external ground truth —
  recall did not fall on a single one — and the feature now has tests, which it did not
  before.
- **PDF table detection no longer invents tables out of prose — or deletes the prose
  when it declines to.** `find_tables()` fires on plenty of things that are not tables,
  and a grid with only one dimension is never one: a single column is prose wrapped in
  pipes, and a single row is a line of text chopped at its word boundaries (on one
  arXiv paper the sentence *"What is the capital of this country?"* was rendered as an
  eight-column table). Those detections are now rejected — but rejecting them was not
  simply a matter of dropping them. Text inside a detected table's bbox is removed from
  the ordinary text stream *before* the table is validated, so a rejection path that
  returned nothing did not demote the region to prose, it **deleted** it: doing that
  silently cost 256 words of real body text across the corpus. Rejected regions now come
  back as paragraphs. The same applied to regions the layout model predicted as tables
  and which turned out not to be — a common misfire on academic PDFs, where suppressing
  the fake tables also removed 530 words of body text with them. Measured across the PDF
  corpus: junk tables `21 → 2`, real tables `37 → 37` (none lost), and body text strictly
  *improves* — the junk grids had been shredding words into per-cell fragments
  (`Gender` → `G` + `ender`), so ~500 real words come back.
- **`merge_hyphenated_words` now actually works on text PDFs.** The option is on
  by default, but for any PDF that did not go through OCR it silently did
  nothing: the parser delegated the merge to PyMuPDF's `TEXT_DEHYPHENATE`
  extraction flag, and that flag is inert — on PyMuPDF 1.28 / MuPDF 1.29 it does
  not change `get_text()` output in any extraction mode. A word split at a line
  break came back as `"hyphen- ation"` instead of `"hyphenation"` in every
  ordinary text PDF. The merge is now performed directly on the extracted text
  blocks (`dehyphenate_blocks()`), moving the continuation word up into the
  preceding line so the joined word survives the line-to-paragraph join that
  callers perform. The existing capitalization rule is unchanged and now applies
  to native text too: an uppercase continuation keeps the hyphen
  (`"Anglo-\nSaxon"` → `"Anglo-Saxon"`), a lowercase one drops it
  (`"be-\nwusst"` → `"bewusst"`), and hyphens not between two letters
  (`"10-\n20"`) are left alone. This is the other half of the fix for #51, which
  addressed only the OCR path — on the explicit assumption that the flag already
  covered native extraction.
- **The options reference regenerates reproducibly.** Two `MarkdownRendererOptions`
  fields default to an `UNSET` sentinel, and the generator rendered it with
  `repr()` — emitting `<object object at 0x...>`, a memory address that changed on
  every run. `docs/source/options.rst` therefore showed a spurious diff after any
  documentation build, burying real option changes in noise. Those fields now
  render as `unset`, matching the wording `all2md --help` already used. Running
  `scripts/generate_options_doc.py` standalone also works now: its `--output` and
  `--narrative` defaults resolved against `scripts/` rather than the `docs/source/`
  tree they named, so a hand-run always failed on a missing narrative file.
- **DOCX no longer opens with a stray blank line.** A Word document whose first
  paragraph is empty (a common template artifact) produced a leading blank line
  in the Markdown output — including when that empty paragraph carried a list
  style, which slipped past the empty-paragraph filter as a blank bullet. Empty
  paragraphs are now dropped uniformly across regular, list-item, and post-list
  paths, and the Markdown renderer strips any leading blank line as a final
  safeguard (so no converter can emit one).
- **Capitalization-aware dehyphenation.** When merging words split across a line
  break by a hyphen (OCR text, `merge_hyphenated_words`), an uppercase
  continuation letter now keeps the hyphen — "Anglo-\nSaxon" becomes
  "Anglo-Saxon" rather than "AngloSaxon" — so legitimately hyphenated compounds
  and names survive instead of being fused.
- **Persistent search index no longer serves stale results.** A keyword index
  saved with `--search-index-dir` (MCP `search_documents`) was reused whenever the
  directory existed, with no record of the corpus it was built from — so pointing
  it at a changed corpus, or a different `paths` set, could silently return stale
  hits. The index now records a fingerprint of the documents and index-relevant
  options at save time and is rebuilt when they no longer match.
- **HTML: an ordered list keeps its `start` attribute instead of renumbering from 1.**
  The HTML parser built the `List` node without ever reading `<ol start="N">`, so
  `<ol start="3">` came back numbered from 1 on every HTML conversion — the Markdown
  renderer already honored `List.start`, the parser just never populated it. Ordered
  lists now carry their start value through (a non-numeric `start` falls back to 1), so
  a list that does not begin at 1 survives conversion and the `markdown → html →
  markdown` round trip.
- **Markdown: multi-paragraph definition lists round-trip without collapsing.** Two
  defects in the definition-list renderer flattened a list on a Markdown round trip: a
  description's paragraphs were joined with a single newline (so a second paragraph
  merged into the first as a lazy continuation on reparse), and consecutive
  term/description groups were separated by a single newline (so the next term merged
  into the previous description). Description blocks and term groups are now separated
  by a blank line and continuation lines indented four spaces, so multi-paragraph
  descriptions and multiple terms survive intact.
- **Markdown: footnote definitions survive parsing under mistune 3.x.** The parser
  recognized only the legacy `footnote_def` token and read identifiers from
  `attrs['label']`; mistune 3.x instead groups definitions in a `footnotes` container of
  `footnote_item` tokens (the label living in `attrs['key']` / the reference's `raw`
  field, with `attrs` holding only a numeric index), so every footnote definition was
  dropped from the AST and every reference lost its identifier. The parser now handles
  the `footnotes` container and reads `key`/`raw` with a `label` fallback; a
  multi-paragraph footnote is additionally rendered with a blank line between its blocks
  and four-space continuation indent, so it no longer collapses into one paragraph on
  reparse.
- **Markdown: a table nested in a list item stays in the list.** A table inside a list
  item was emitted at column zero instead of under the item's content margin, so on a
  Markdown round trip it re-parsed as a top-level sibling and broke the list apart.
  Idempotency did not catch it — the broken output was stable — but the round-trip
  benchmark's HTML-equivalence oracle did. Table rendering now shifts every line to the
  current indent, mirroring code-block handling, so the table stays inside its item; at
  the top level the indent is empty and output is unchanged.
- **A long single line is no longer mistaken for a file path and leaked as `OSError`.**
  During source resolution `LocalPathRetriever.can_handle` called `Path(value).exists()`
  on raw input before the parse-error wrapper, so a one-line string whose path component
  exceeds the OS name limit raised `OSError(ENAMETOOLONG)` and escaped `convert()`
  instead of surfacing as an `All2MdError`. The stat calls are now guarded (mirroring the
  existing guard in the parser base), so oversized inline content is handled as content.

### Performance

- **Faster CLI cold start.** Building the dynamic CLI parser imported every format's
  options module and introspected each field, adding ~1.7s to startup even when the
  invocation never needed it. `--version`/`-V` and `--about`/`-A` are now short-circuited
  before the parser is built (dropping `--version` from ~2.0s to ~0.8s, the bare import
  cost), `AttachmentOptionsMixin` is imported from `all2md.options.common` rather than the
  eager `all2md.options` package, and `get_type_hints()` is memoized per options class —
  cutting `create_parser()` from ~1.7s to ~0.24s after a warm import, which also roughly
  halves the small-file conversion path. A cold-start benchmark (`benchmarks/startup.py`)
  guards these wins against regression.
- **Cheaper repeated and batch conversions.** Four conversion-hot-path wins help
  many-small-file and repeated-conversion workloads: the flattened, priority-sorted
  converter list is memoized — and invalidated on register/unregister — instead of being
  rebuilt on every `detect_format`; `check_version_requirement` is cached per
  `(package, spec)` so the dependency-guard decorator stops re-reading installed versions
  and re-parsing specifiers on every parse/render; resolved option type hints are shared
  across option construction; and DOCX conversion with `attachment_mode="skip"`
  short-circuits before reading the image blob (output is byte-identical).

## [1.8.2] - 2026-07-09

### Fixed

- **Bullet lists no longer disappear when rendering DOCX with a custom template.**
  When a template lacked the `List Bullet` / `List Number` styles, the generated
  numbering part interleaved `w:abstractNum` and `w:num` elements. `CT_Numbering`
  requires every `w:abstractNum` to precede every `w:num`; Word does not reject the
  malformed part but silently mis-associates the stray definition, so bulleted lists
  rendered as plain paragraphs. Numbering definitions are now spliced in ahead of any
  existing `w:num`, which also fixes templates that already ship a numbering part
  (`--docx-renderer-template-path`, `DocxRendererOptions.template_path`).
- **Generated bullets use the correct glyph.** The bullet level specified `U+00B7`
  (MIDDLE DOT) while pinning the run font to Symbol, yielding the wrong character.
  It now uses `U+F0B7`, the Symbol font's bullet, matching Word's own output.
- **Generated list styles keep their names.** `List Bullet` / `List Number` were
  created as custom styles, colliding with Word's latent built-ins and getting
  renamed to `List Bullet1` / `List Number1` — so any styling a template applied to
  `List Bullet` never took effect. They are now created as built-in styles.

### Changed

- CI now runs on pushes to and pull requests against `release/**` branches, so patch
  releases cut from a release tag get a full lint/type/test run before merge.

## [1.8.1] - 2026-07-06

### Added

- **`--remote-input-no-require-head-success`.** Remote document fetching
  (``all2md https://…``) previously always required a successful HEAD request
  before downloading, with no way to opt out — servers that reject or mishandle
  HEAD could not be read at all. ``RemoteInputOptions`` gains
  ``require_head_success`` (default ``True``) with a matching CLI flag and
  ``ALL2MD_REMOTE_INPUT_REQUIRE_HEAD_SUCCESS`` environment variable.

### Fixed

- **Legacy `<center>` no longer swallows page content.** ``<center>`` was not in
  the HTML parser's block-element set, so pages that wrap their main content in
  it — notably Hacker News item pages — converted to empty output. It is now
  treated as a block container and its children (paragraphs, tables, …) are
  preserved.
- **Options docs now list only flags that actually exist.** The auto-generated
  options reference invented ``--network-*`` flags with no per-format prefix and
  showed positive forms of boolean flags the CLI only exposes negated
  (e.g. ``--html-network-no-require-https``). The generator now mirrors the CLI
  builder's real naming rules (per-format ``--<format>-network-*`` /
  ``--<format>-renderer-network-*`` prefixes, negated defaults, skipped internal
  fields), and every emitted flag is cross-checked against the live parser.

### Security

- **Redirect limits are now actually enforced.** The ``max_redirects`` check ran
  in an httpx *response* event hook, which fires before httpx assigns
  ``response.history`` — so the redirect count it inspected was always empty and
  the limit never triggered. Enforcement now uses httpx's native
  ``max_redirects``, surfacing violations as ``NetworkSecurityError``.
- **Four `NetworkFetchOptions` fields were accepted but silently ignored** when
  fetching attachments/images: ``max_redirects``, ``allowed_content_types``,
  ``max_requests_per_second``, and ``max_concurrent_requests``. They are now
  wired through a single shared fetch helper used by the HTML parser and the
  DOCX/EPUB/ODP/ODT/PDF/PPTX renderers (rate limiting is applied per converter
  instance), with a guard test asserting every field of the dataclass is
  forwarded so new fields can't silently drop out again.

## [1.8.0] - 2026-07-01

### Added

- **`all2md help cheatsheet`.** A bundled, grouped quick reference of the most common
  commands (convert, view/serve/edit, extract/navigate, grep/search, chunk, diff/lint,
  generate, transforms, stdin pipes, utilities), printable offline from the terminal
  (`--rich` renders it as Markdown). The cheatsheet ships in the wheel as a single
  source of truth and is mirrored into the docs (:doc:`cheatsheet`); the quick-help
  footer now points at it.

- **`all2md chunk`: provenance-aware document chunking for RAG/LLM pipelines.**
  Splits any supported document into chunks and emits them as JSONL (one object
  per line) — or ``--format json``/``pretty``. Unlike flat-text chunkers, every
  chunk carries AST-derived provenance: its section heading/level, and the source
  page span where the parser tracks it (PDF and friends). Eleven strategies:
  ``semantic`` (default; section-bounded real-token windows), ``heading``,
  ``section``, ``auto`` (coarse, one chunk per boundary), and ``token``,
  ``sentence``, ``paragraph``, ``word``, ``line``, ``char``, ``code`` (fine).
  ``--max-tokens``/``--overlap``/``--min-tokens`` bound size; ``--max-heading-level``,
  ``--include-preamble``/``--heading-merge`` toggles control structure;
  ``--token-counter {auto,tiktoken,whitespace}`` selects the tokenizer. Real BPE
  token counting uses ``tiktoken`` (new optional extra: ``pip install all2md[chunk]``);
  count-only strategies fall back to a whitespace approximation when it is absent.
  Element handling: ``--avoid-table-split`` and ``--avoid-code-split`` keep each table
  or fenced code block whole (one atomic chunk rather than fragmenting it),
  ``--drop-elements image,table,…`` strips noisy node types before chunking,
  ``--elide-data-uris`` (on by default) replaces long base64 ``data:`` URIs with a short
  placeholder so embedded images never inflate token counts or shred into noise, and
  ``--attachment-mode {skip,alt_text,save,base64}`` (plus any ``[pdf]``/``[html]``/
  top-level converter keys in a config file) controls how the underlying conversion
  handles images — so base64 blobs need never reach a chunk. Exposed from Python as a
  one-call ``all2md.chunk(source, …)`` (mirrors ``to_markdown``: converts and chunks in a
  single step, deriving ``document_id``/path from the source and forwarding converter
  kwargs), with ``all2md.chunking.chunk_ast(doc, …)`` for an AST you already hold; both
  return ``ProvenanceChunk`` records. The fine-grained chunkers are vendored from the
  ``localvectordb`` sister project.
- **Mermaid diagrams, syntax highlighting, and custom themes for `view`/`serve`.**
  The browser preview (`all2md view`) and local server (`all2md serve`) now render
  ```mermaid``` fences as diagrams (via mermaid.js) and syntax-highlight fenced code
  and raw source files (via highlight.js). Both are on by default with graceful
  offline degradation, toggle off with ``--no-mermaid`` / ``--no-syntax-highlight``,
  and pick dark variants under ``--dark``. Mermaid rendering is also exposed on the
  HTML renderer via the new ``HtmlRendererOptions.render_mermaid`` (off by default;
  ``view``/``serve`` enable it). ``serve``'s directory listing is rewritten as an
  aligned table (Name/Size/Modified/Created) plus a card view with a
  localStorage-remembered toggle and HTML-escaped names. ``--theme`` now also accepts
  a plain ``.css`` file (wrapped in a minimal shell) and a theme name registered in a
  new ``[themes]`` config table. New "Document Viewer & Server" guide (:doc:`viewer`).

### Fixed

- **`merge_hyphenated_words` now applies to OCR text.** PyMuPDF's
  ``TEXT_DEHYPHENATE`` flag only affects native text extraction, so words
  hyphenated across a line break (``be-\nwusst``) survived unmerged whenever a
  PDF page went through OCR (``--pdf-ocr-enabled``), even with
  ``merge_hyphenated_words = true``. OCR output is now dehyphenated the same way,
  joining the split halves (``bewusst``). Numeric ranges (``10-\n20``) and
  hyphens not sitting between two letters are left untouched. (#51)
- **Config-file discovery is now bounded at the home directory.**
  ``find_config_in_parents()`` walked from the working directory all the way to the
  filesystem root, so an ``.all2md.*`` sitting in a shared parent (a drive root,
  ``/``) would silently apply to every project underneath it. The upward walk now
  stops at ``Path.home()`` (inclusive). Real behavior is unchanged — ``~/.all2md.*``
  is still found, and the home fallback still covers a working directory outside the
  home subtree.

## [1.7.1] - 2026-06-25

### Added

- **Lint profiles: `all2md lint --profile NAME`.** Curated, named rule bundles
  built entirely from the existing 47 rules — ``prose`` (typographic polish for
  long-form writing, ideal for a converted DOCX), ``accessibility`` (alt text,
  link/table semantics, heading hierarchy at error severity), and
  ``technical-docs`` (structure and links enforced, prose typography relaxed).
  ``--list-profiles`` prints them with descriptions. Profiles are a base layer:
  config files and CLI flags layer on top in precedence ``profile`` < config file
  < CLI flags. Exposed from Python via ``all2md.linter.get_profile_config`` /
  ``available_profiles``. New "Linting & Enforcing a Style Guide" how-to guide in
  the docs walks the full convert → lint → fix → profile workflow.
- **`--extract` is now repeatable and understands tables and figures.** In
  addition to sections (by name/pattern or ``#:`` index) and ``line:`` ranges,
  ``--extract`` now selects tables (``table:2``, ``table:1-3``, ``table:*``) and
  figures/images (``figure:1``, ``image:*``). Pass ``--extract`` multiple times to
  pull several pieces at once; results are emitted in the order the flags appear,
  separated by ``---``. A single ``line:`` range still cannot be mixed with other
  selectors.
- **`--extract … ::N` word limit.** Append ``::N`` to a selector to cap its output
  at roughly ``N`` words, cut at node boundaries so the result stays valid (e.g.
  ``--extract "Introduction::500"``).
- **`--slice X/Y` paging.** Return the Xth of Y semantic slices of a document to
  stdout/file without writing split files. The document is divided into exactly
  ``Y`` balanced slices at section boundaries, and the chosen slice is emitted with
  a footer hint pointing at the next slice. Mutually exclusive with
  ``--extract``/``--outline``/``--split-by``/``--collate``.
- **`--head [N]`, `--tail [N]`, and `--lines START:END`.** Simple windows over the
  rendered Markdown output (1-based, inclusive), mirroring ``head``/``tail`` and the
  existing ``--extract line:`` range. ``--head``/``--tail`` default to 10 lines and
  honor ``--line-numbers``.

### Fixed

- **GFM tables nested in list items and blockquotes are now parsed.** Pipe tables
  indented inside a list item or ``>`` blockquote were previously left as plain text;
  they are now recognized and parsed into table nodes.

## [1.7.0] - 2026-06-24

### Changed

- **`--pager` no longer refuses to page Rich output on Windows/WSL.** Paging is
  left to the environment via ``PAGER``/``MANPAGER`` and the platform default.
  When ``--pager --rich`` is used on Windows without a configured ``PAGER`` (where
  the default ``more`` mangles ANSI color codes), all2md now prints a one-line hint
  pointing at an ANSI-capable pager such as ``less -R`` instead of silently
  dropping paging.
- **EML: HTML and RTF bodies keep their formatting.** Email bodies converted from
  HTML (with ``convert_html_to_markdown``) or RTF are now re-parsed into rich AST
  nodes, so headings, bold/italic, links, and lists survive into the output
  instead of being flattened to escaped plain text. Genuine plain-text bodies are
  still treated as plain text, and raw HTML is never passed through (the Markdown
  renderer escapes it by default), preserving the parser's sanitization stance.

### Added

- **`[rich]` config table for theming `--rich` terminal output.** A new
  ``[rich]`` table in the config file customizes the colors Rich uses for
  Markdown elements (headings, links, block quotes, list bullets, inline code,
  ...) in ``--rich`` output. Bare element names auto-prefix to ``markdown.*``;
  dotted keys pass through verbatim; invalid or non-string entries are skipped
  with a warning. Previously only code-block syntax themes were configurable.
  ``all2md config generate`` emits a commented ``[rich]`` example.
- **`all2md help markdown` (and `help md`).** Added as aliases for the verbose
  ``help common-markdown-formatting`` topic, matching the ``help <format>``
  pattern used by every other format.
- **`view`/`serve` honor converter options from the config file.** A single
  config file now drives ``all2md``, ``view``, and ``serve`` identically -- e.g.
  ``[pdf] detect_columns = true`` or a top-level ``attachment_mode`` applies when
  viewing or serving, not just when converting. (``serve`` still forces base64
  attachments so images render in-browser.)
- **Shorthand flags for `view` and `serve`.** ``view`` gains ``-d/--dark``,
  ``-w/--window``, ``-t/--theme``, ``-x/--extract``, ``-N/--no-wait``. ``serve``
  gains ``-p/--port``, ``-H/--host``, ``-B/--browse``, ``-C/--config``, and a new
  ``-a/--address HOST:PORT`` that sets host and port together (``-a 0.0.0.0:9000``,
  ``-a :9000``, ``-a host:``). Host uses ``-H`` because ``-h`` is reserved for
  ``--help``.
- **EML: RTF message bodies are converted to Markdown.** Emails whose body is an
  ``application/rtf`` / ``text/rtf`` part (e.g. Outlook messages exported via
  libpst/readpst) previously yielded empty content; the RTF body is now routed
  through the existing RTF parser as a fallback after plain-text and HTML, and
  rendered to Markdown. Controlled by the new ``include_rtf_parts`` option
  (``--no-include-rtf-parts``). (GitHub #39)

## [1.6.0] - 2026-06-18

### Added

- **`list_workspace_files` MCP tool.** A new read-only tool (enabled by default)
  that lets an agent discover the files it is allowed to read before reading or
  editing them. Returns each file's absolute path and size, supports a glob
  ``pattern`` and a workspace-relative ``subdirectory`` scope, recurses by
  default, and flags ``truncated`` when the listing is capped. Toggle with
  ``--enable-list-files`` / ``--no-list-files`` or
  ``ALL2MD_MCP_ENABLE_LIST_FILES``.
- **Additional read-only folders for the MCP server.** A new
  ``--additional-read-dirs`` flag and ``ALL2MD_MCP_ADDITIONAL_READ_DIRS``
  environment variable append folders to the read allowlist only (never the
  write allowlist), and are surfaced in the MCPB manifest.
- **Batch, in-place `edit_document`.** `edit_document` now accepts an ordered
  ``edits`` batch applied to a single parse; the batch is atomic (any failure
  writes nothing). When a batch contains a mutating action, the document is
  written back to disk in its original format (``disk_written`` / ``output_path``
  in the response). In-place write-back supports md/html/docx/pptx/rst/epub;
  other formats and read-only targets fail with a clear message. Responses echo
  only the edited region, not the whole document.

### Changed

- **`edit_document` auto-detects the source format** instead of assuming
  Markdown, so a ``.docx`` (or html/rst/epub/…) is parsed correctly rather than
  yielding zero sections and cryptic index errors. Mutating edits now require the
  target to be within the **write** allowlist (it was read-only before). DOCX
  write-back uses the original file as a template to preserve styles where
  possible.
- **MCP path handling.** Relative paths and bare filenames are resolved against
  the workspace (the read/write allowlist acts as the working directory) across
  the read, edit, outline, diff, and save tools. A source that is unmistakably a
  file path but cannot be found now fails loudly — listing the folders searched —
  instead of being silently treated as inline document text.

### Fixed

- **MCP stdio protocol corruption on PDFs.** PyMuPDF prints an advisory to
  stdout when processing PDFs, which corrupted the JSON-RPC channel and crashed
  the connection for any PDF. The server now redirects fd 1 → stderr around each
  tool's conversion work and sets ``PYMUPDF_MESSAGE=fd:2`` as an import-time
  backstop.

## [1.5.0] - 2026-06-15

### Added

- **MCP query tools.** The MCP server gained three read-only tools so an agent
  can query a document corpus, not just convert single files: `search_documents`
  (grep plus keyword/BM25 search across a corpus, returning ranked snippets),
  `diff_documents` (compare two documents of any format with unified or JSON
  output), and `get_document_outline` (list a document's heading structure, with
  indices aligned to `edit_document`'s `#N` notation). All three are enabled by
  default and read-only; each has its own `--no-<tool>` flag and
  `ALL2MD_MCP_ENABLE_<TOOL>` environment switch, and path inputs are enforced
  against the read allowlist. `search_documents` rebuilds a fresh in-memory index
  per call by default; opt into a persistent keyword index with
  `--search-index-dir` / `ALL2MD_MCP_SEARCH_INDEX_DIR` (validated against the
  write allowlist). Vector/hybrid search modes are rejected with a clear error.
- **Interactive `all2md batch` wizard.** A guided workflow that walks through file
  selection (with a file-type preview), output layout, attachment handling,
  per-format options, and advanced parameters, then prints the equivalent
  command and offers to run it. Uses Rich when available, with a plain-input
  fallback.
- **Near-source batch attachments.** With `--preserve-structure` and
  `--attachment-mode save` (and no explicit `--attachment-output-dir` /
  `--attachment-base-url`), saved attachments are now co-located in a shared
  `.attachments` folder beside each output file and linked with relative paths.
  Explicit overrides and the legacy single-folder behavior are preserved.
- **Batch help and docs.** The multi-file flags are now grouped under a "Batch
  options" group so `all2md help batch` works, `all2md help attachments` resolves
  to the global attachment topic, and a new `batch` page documents the
  batch-conversion CLI.
- **Material for MkDocs markdown syntax.** The markdown parser now understands
  several niche flavor constructs common on MkDocs sites: admonitions
  (`!!! note "Title"`) and their collapsible `???` / `???+` variants, and the
  pymdownx inline mark family — highlight (`==text==`, a new `Mark` AST node),
  insert/underline (`^^text^^`), superscript (`^text^`) and subscript
  (`~text~`). Admonitions round-trip to native `!!!` / `???` blocks on the
  `markdown_plus` flavor and degrade to labelled block quotes elsewhere; marks
  round-trip on flavors that support them and otherwise fall back to HTML.
  Controlled by the new `parse_marks` / `parse_admonitions` options
  (`--no-parse-marks`, `--no-parse-admonitions`).
- **Dark mode for `all2md edit`.** The in-browser editor now has a 🌙/☀️ toggle in
  its header, a `--dark` flag, and an `[edit]` config `dark = true` setting. The
  toggle choice is remembered across launches via the browser's `localStorage`.
- **Standalone-window mode for `all2md view` and `all2md edit`.** A new `--window`
  flag (and matching `[view]`/`[edit]` config setting) opens the preview/editor in
  a native OS window with no address bar or browser chrome. It uses the new
  optional `pywebview` dependency (`pip install all2md[window]`); without it,
  `all2md` prints a hint and falls back to a normal browser tab.

### Changed

- The raw-Markdown pane in `all2md edit` now uses a monospace font, matching the
  expectation for editing source text (the rendered preview pane is unchanged).

### Fixed

- **Definition lists are now parsed.** The `parse_definition_lists` option and
  its AST handling existed, but the underlying mistune plugin was never enabled,
  so `Term` / `: definition` syntax was silently dropped. It is now wired up
  (and the handler updated for the current mistune `def_list_item` token).
- **MCPB bundle now ships `rank-bm25`.** The `search_documents` MCP tool defaults
  to keyword (BM25) mode, but the Claude Desktop bundle didn't install
  `rank-bm25`, so corpus search failed out of the box with an install hint. The
  bundle now depends on `rank-bm25` directly (not the full `search` extra, whose
  `faiss-cpu` / `sentence-transformers` back the vector/hybrid modes that the MCP
  server rejects).

## [1.4.0] - 2026-06-11

### Added

- **EasyOCR engine for PDF OCR.** A new binary-free OCR backend, selectable via
  `OCROptions(engine="easyocr")` or `--pdf-ocr-engine easyocr`. Unlike the
  default Tesseract engine it needs no system binary (`pip install
  all2md[ocr-easyocr]`); it pulls in PyTorch and downloads recognition models on
  first use. Added an `OCROptions.gpu` flag (EasyOCR only). Tesseract remains
  the default with unchanged behavior.

### Fixed

- Corrected stale OCR CLI flags in the README (`--ocr-*` → `--pdf-ocr-*`).
- `rcat` opened a transient console window that closed instantly on Windows
  instead of rendering in the terminal (regression in 1.3.0). When the Windows
  context-menu integration added a `[project.gui-scripts]` table, the `rcat`
  entry point was inadvertently absorbed into it, so its launcher used the GUI
  subsystem and detached from the console. Moved `rcat` back to
  `[project.scripts]`; it renders in the terminal again.

## [1.3.0] - 2026-06-11

### Added
- `all2md llm-minify` — a token-lean conversion command for feeding documents to LLMs. The default preset keeps Markdown structure (headings, lists, code, tables) while dropping comments, frontmatter, and raw HTML, replacing embedded base64 image data with an alt-text-only reference (so a single inlined screenshot no longer costs tens of thousands of tokens), and collapsing redundant blank lines and interior whitespace. `--aggressive` (alias `--text`) strips all formatting down to bare text, and `--strip-links`/`--strip-images`/`--strip-formatting` layer additional pruning on top of either preset.
- Windows right-click context-menu integration via `all2md context-menu` (per-user, no administrator rights). It installs a **View** entry on files (browser preview), an **Edit** entry on files (in-browser editor), and a **Serve** entry on folders (local server). `install` registers View by default; add `--edit`, `--serve`, or `--all` for the others. `status` reports which entries are installed and `uninstall` removes them all. The file entries honor `--extensions`/`--all-text` for which file types they appear on; the folder Serve entry is unaffected.
- `generate-site` gained MkDocs, Zola, and Eleventy generators, joining the existing static-site backends.

### Changed
- JSON, YAML, TOML, and INI inputs now convert to a fenced, syntax-highlighted code block by default instead of a table/definition-list document (comments are preserved for the formats that have them). This is easier to read and round-trips cleanly. Pass `--<fmt>-no-literal-block` (e.g. `--json-no-literal-block`) to restore the previous structured-document output.
- In `all2md view` and `all2md serve`, external links now open in a new browser tab (`target="_blank" rel="noopener noreferrer"`) so clicking an off-site link no longer navigates away from the document; internal and relative links are unchanged. Plain `--to html` output is unaffected.
- Restructured the bundled agent skills into a single `all2md` skill following Anthropic's progressive-disclosure pattern: a lean `SKILL.md` overview that routes to per-task guides under `references/` (`read`, `convert`, `generate`, `grep`, `search`, `diff`), replacing the previous six top-level `all2md-*` skills. `install-skills` installs the one skill tree; `llm-help <topic>` maps to the reference files (topics unchanged, plus `overview`).
- Faster CLI startup: a generated converter manifest lets the CLI resolve formats without importing every converter module at launch.

### Fixed
- `auto` OCR mode now recovers scanned PDFs that previously came back empty. The per-page heuristic counts meaningful (alphanumeric) characters instead of raw string length, so pages whose extracted "text" is only whitespace or invisible glyphs now trigger OCR; a document-level safety net additionally re-runs OCR when the entire document renders near-empty under `auto`. When OCR is disabled, a hint now suggests `--pdf-ocr-mode force`.
- Corrected stale/renamed CLI flags throughout the bundled skills and docs (GitHub issue #16). Notably `--html-standalone` (HTML is standalone by default; use `--html-renderer-no-standalone` for a fragment), `--docx-template` → `--docx-renderer-template-path`, `--pdf-page-size` → `--pdf-renderer-page-size`, `--jinja-template*` → `--jinja-renderer-template*`, `--pdf-detect-tables` → `--pdf-table-detection-mode`, search `--semantic`/`--mode bm25` → `--vector`/`--keyword`, and several others. Added a regression test that fails if any removed flag reappears in bundled skill content.

### Documentation
- Comprehensive documentation audit: split the overview into a user-facing guide and a separate architecture-internals page, reconciled configuration-precedence docs, removed overlapping/duplicated guidance, and fixed a range of accuracy and correctness errors across the guides. The supported-format matrix is now auto-generated from the converter registry during the Sphinx build, so it can no longer drift from the code.

## [1.2.0] - 2026-05-29

### Added
- Config-file support for the `view`, `serve`, `diff`, `edit`, `arxiv`, and `generate-site` subcommands. Each command reads its own same-named section — `[view]`, `[serve]`, `[diff]`, `[edit]`, `[arxiv]`, `[generate-site]` — from `.all2md.toml`/`.yaml`/`.json` (or the equivalent `[tool.all2md.<command>]` block in `pyproject.toml`), so flags like `view --no-wait` or `serve --port` can be set once instead of typed every time. Precedence is built-in default < config section < explicit CLI flag, and every one of these commands now also accepts `--config <path>` and `--no-config`, mirroring the main converter. Keys are the option name (hyphens or underscores both work); only the matching section is read, so subcommand config never affects a normal conversion and vice versa. A config value can also satisfy an otherwise-required option (e.g. `[arxiv]` with `output = "paper.tar.gz"` lets `all2md arxiv paper.tex` run without `-o`).
- `all2md config generate` now emits a template section for each of those subcommands alongside the format sections, so generating a config is the quickest way to discover every available subcommand key and its default. See the new "Subcommand Options" section in `docs/source/configuration.rst`.

### Fixed
- The main converter no longer mishandles non-format config sections (`[view]`, `[serve]`, `[diff]`, etc.) when the input format can't be determined (stdin or failed detection). On that fallback path, any format-qualified option was previously applied blindly, so a subcommand section's keys (e.g. `port`, `no_wait`) could be injected as parser keyword arguments and crash the conversion. The fallback is now restricted to recognized parser/renderer format prefixes; unrecognized sections are dropped.

## [1.1.3] - 2026-05-21

### Added
- `rcat` — a standalone "rich cat" command equivalent to `all2md --rich`. Renders any supported document with rich terminal formatting (syntax highlighting, colors) and automatically falls back to plain Markdown when output is piped or redirected, so `rcat doc.pdf` pretty-prints while `rcat doc.pdf | grep ...` stays parseable.
- `all2md serve` now accepts glob patterns (e.g. `all2md serve "docs/*.docx"`). The pattern's anchor directory is served as a listing filtered to matching files; a `**` segment enables recursive matching. The background live-rescan continues to honor the filter, and a hand-authored `index.html`/`README.md` no longer overrides the filtered listing.
- `--include-hidden` flag for both conversion and `all2md serve`. Dot-files and dot-folders are now skipped by default when scanning directories or expanding globs; pass `--include-hidden` to include them. Explicitly named files (even hidden ones) are always converted.
- `-f` as a short alias for `--force-rich`.
- `install-skills`, `edit`, `lint`, and `arxiv` subcommands now appear in the `all2md --help` listing (previously hidden).

### Fixed
- `--force-rich` now actually emits ANSI styling when stdout is not a TTY, so piping forced rich output to a pager works (e.g. `rcat file --force-rich | less -R`). Previously the forced-rich path still produced plain text because the Rich console was not placed into terminal mode.

## [1.1.2] - 2026-05-20

### Added
- `all2md serve` now auto-renders an `index.html`, `index.htm`, `index.md`, or `README.md` (case-insensitive, priority order) from the served directory through the active theme instead of the generated file listing. Applies to every directory the server can reach, including subdirectories in `--recursive` mode. New `--force-auto-index` flag opts back into the generated listing.
- `all2md serve` directory mode now picks up newly added, removed, and modified files automatically via a background polling thread. New `--poll-interval SECONDS` flag (default `2.0`, set `0` to disable) controls the rescan cadence; on detected change the cached index page is invalidated and stale file-cache entries for vanished files are dropped.
- Line-number navigation for the CLI. `--line-numbers`/`-ln` annotates Markdown output with line numbers: `--outline --line-numbers` labels each heading with the line it occupies in the full conversion, a normal conversion numbers every line (`cat -n` style), and `--extract` keeps the returned lines' original numbers. Line numbers reference the Markdown rendering and are ignored for other targets.
- `--extract line:X-Y` selects content by output line range (`line:42`, `line:42-87`, `line:42-`, or `line:1-10,42-87`; 1-based, inclusive). The selection is taken on the Markdown rendering and re-parsed so it can still render to any `--to` target. Paired with `--outline --line-numbers`, this lets a reader (or an LLM/agent) map a document then pull back just the range it needs.

### Changed
- `all2md serve` now handles requests on per-connection threads (`ThreadingHTTPServer`), so a slow conversion no longer blocks other visitors.

### Fixed
- `all2md serve` Ctrl+C shutdown was previously delayed until the next inbound request arrived to unblock `select()` on Windows. The server now runs `serve_forever()` in a background daemon thread and the main thread reacts to SIGINT immediately, calling `httpd.shutdown()` for a prompt clean exit.
- `--to`/`--output-format` was silently ignored when converting to stdout (e.g. `all2md doc.md --to html` printed Markdown). The option is now tracked as explicitly provided, so it is honored for stdout and takes precedence over output-path extension inference; `ALL2MD_OUTPUT_FORMAT` also works as a default.
- Short UTF-8 files could be mojibaked when chardet misdetected rare multi-byte characters (en-dash, em-dash, smart quotes) as Windows-1252 (e.g. turning "–" into "â€""). A strict UTF-8 decode is now attempted first; since invalid UTF-8 byte sequences raise rather than mis-decode, a successful decode is definitively correct.

## [1.1.1] - 2026-05-15

### Added
- New PDF parsing options for handling brittle real-world layouts: `min_image_dimension` (filter decorative artifacts under a pixel threshold), `filter_header_footer_images` (drop images sitting inside detected page-header/footer bands), `collapse_excess_whitespace` (collapse long whitespace runs that PDF spans use as layout padding), `dedup_running_headings` (merge split numbering-prefix headings like `"I."` + `"Background"` into `"I. Background"`), and `annotate_rotated_text` (opt-in `*[rotated 90° counter-clockwise]*` marker; default off).
- DOCX round-trip formatting preservation. `to_ast`/`from_ast`/`from_markdown`/`convert` accept a new `preserve_formatting` kwarg, and `all2md edit` gains a `--preserve-formatting` flag (on by default for `.docx` → `.docx`; pass `--no-preserve-formatting` to opt out). Round-tripping a `.docx` through Markdown now keeps page setup, theme, headers/footers, and named paragraph styles instead of collapsing them to defaults. The parser stashes `paragraph.style.name` on AST nodes via `metadata['source_style']`, and the renderer re-applies it when the template defines the style — so custom paragraph styles like "Chapter Title" survive instead of degrading to "Heading 1". `to_ast` auto-stashes `Document.metadata['source_path']` for file-path inputs so the original document can be reused as a rendering template. Out of scope: run-level character styles still collapse on round-trip (tracked separately).
- `DocxRendererOptions.clear_template_body` (default `False`) — gates whether a loaded `template_path` keeps its body content (letterhead use case) or has it stripped before the AST is rendered (round-trip use case). Section properties, headers/footers, and style definitions are always preserved.
- Corpus benchmark harness under `benchmarks/corpus/` — pulls deterministic samples from arxiv, PubMed Central, govdocs1, Apache POI, and Enron, times conversion, and emits a stratified Markdown report. Companion `inspect` command saves converted Markdown next to the source for manual quality review on the slowest, largest, and random subsets. See `benchmarks/corpus/README.md` and the new "Corpus Benchmark Harness" section in `docs/source/performance.rst`.
- Manual-dispatch GitHub Actions workflow (`.github/workflows/benchmark.yml`) that runs the corpus harness on a clean `ubuntu-latest` VM, caches the ~1 GB corpus between runs, and uploads results as a 90-day workflow artifact. Use for reproducible perf numbers when the local dev box is too noisy.
- Benchmark CLI ergonomics: `purge` subcommand to delete the ~1 GB corpus cache, `--purge-after` flag for post-run cleanup (CI / ephemeral disks), and `--use-layout-model` to opt back into the optional `pymupdf-layout` ONNX classifier — off by default in the benchmark for reproducibility across machines.
- Reference benchmark snapshots under `benchmarks/reference/` — committed before/after `.md` + `.json` reports (`b0e4224-baseline`, `3516bc9-optimized`) that anchor the performance numbers cited in the docs.
- New documentation page `docs/source/optimizations.rst` walking through the v1.1.1 PDF performance work: methodology (corpus benchmark + cProfile + inspect), headline numbers, the 000887.pdf case study (5.6 min → 11.65 s), per-commit attribution, and a "what's still slow" section.

### Changed
- PDF table detection in the default mode now skips PyMuPDF's `find_tables()` on pages with no ruling-line drawings or large closed rectangles. Avoids ~1s/page of wasted work on prose-only pages where `find_tables()` would either return nothing useful or fire on decorative frames that downstream guards already reject. Net impact on the 149-doc corpus benchmark: 21.4 min → 6.7 min total (3.2x faster); PDF p50 8.5s → 728ms (12x); the slowest single file 5.6 min → 11.65 s (28x). The new `page_has_table_signals()` helper is conservative on error (returns True / runs `find_tables`) so PyMuPDF quirks can't silently lose real tables. `table_detection_mode="pymupdf"` is unchanged — explicit opt-in to always-run behavior. See `docs/source/optimizations.rst` for the full writeup.
- `image_placement_markers` no longer applies when `attachment_mode="alt_text"` (the default). Markers had no URL to target in that mode, so `![Image from page N]()` placeholders were just noise. The option now only takes effect in `save` and `base64` modes. As a side effect, image-heavy PDFs in the default mode also skip pixmap decoding entirely (≈160 decodes avoided on a typical 32-page workshop PDF).
- DOCX rendering re-applies parser-stashed `source_style` paragraph styles when the template defines them, rather than always falling back to built-in heading mapping.
- `DocxRendererOptions` field order: `network` moved to the end so the auto-generated options docs read in a more natural order. All fields remain keyword-friendly with defaults.

### Fixed
- PDF heading detection misclassified the body=11pt / header=12pt convention as body text (the 1.2 size-ratio default produced an empty `header_id`), silently ignored bold-only header styles, and classified mixed-style lines by `spans[0]` only. Spans are now aggregated per line and style requirements are enforced.
- PDF rotated text flooded output with one `*[rotated 90° counter-clockwise]*` marker per line (~280 markers on the "Attention Is All You Need" figure-axis labels). Consecutive rotated spans are now grouped within blocks and merged across blocks via metadata, and the annotation is opt-in via the new `annotate_rotated_text` option.
- PDF table detection fired on TOC dot-leader regions, decorative frames, and oversized empty grids in both PyMuPDF's `find_tables()` and the ruling-line fallback. Shared size, sparsity, uniformity, and dot-leader-ratio guards now reject pathological detections in both paths rather than emitting them as garbage tables.
- PDF `attachment_mode="alt_text"` emitted 100+ empty `![Image from page N]()` placeholders on image-heavy documents. `extract_page_images()` now returns early in `alt_text` mode (suppresses the placeholders and avoids decoding every pixmap only to throw the bytes away).
- Tiny decorative PDF images (logo strokes, signature artifacts) and images sitting inside detected page-header/footer regions are no longer emitted as ghost markers — see the new `min_image_dimension` and `filter_header_footer_images` options.

## [1.1.0] - 2026-05-01

### Added
- `all2md edit FILE` command — launches a local web-based editor (Toast UI Editor v3.2.2 with Markdown and WYSIWYG modes) pre-loaded with any supported document converted to Markdown. Saves back to disk in any installed target format, with automatic `.bak` creation when overwriting. For `.md` sources the default save target is the original file (overwrite enabled); for any other format the default target is a sibling `.md` file (overwrite disabled). Toast UI assets are vendored under `themes/assets/` and served from `/assets/` with a strict allow-list.
- Linter v2: 27 new rules across three new categories and four expanded ones, bringing the total to 47 built-in rules. New categories: **LST** (lists), **TBL** (tables), **IMG** (images). Expanded categories: STR (`short-section`, `empty-document`, `excessive-nesting`), HDG (`heading-as-sentence`, `heading-url`), LNK (`insecure-link`, `link-text-is-url`), TYP (`ellipsis-character`, `space-before-punctuation`, `consecutive-punctuation`).
- Auto-fix framework: `all2md lint --fix` applies safe auto-fixes in place. Seven rules ship with safe fixes attached: TYP001 (trailing-spaces), TYP002 (multiple-spaces), TYP003 (straight-quotes), TYP004 (double-hyphens), TYP006 (ellipsis-character), TYP007 (space-before-punctuation), and STR004 (empty-heading).
- `--dry-run` flag for `lint --fix`: report what would be changed without writing the file.
- Public API: `all2md.linter.lint_and_fix_document()`, `lint_and_fix_file()`, `LintFixResult`, `LintFix`, `FixSafety`, `FixContext`, `apply_fixes`.
- Reporters now surface auto-fix results: the text reporter prints per-file `applied N fix(es)` plus deferred-conflict counts; the JSON reporter adds `applied_fixes`, `skipped_fixes`, `pre_fix_violations`, and `rewritten` keys per result entry.

### Changed
- `Violation.fixable` is now a derived `@property` (`fix is not None`) rather than a stored field. Code that constructs `Violation(..., fixable=True)` will need to pass a `LintFix` instead.
- `LintRule.build_violation()` accepts an optional `fix=` keyword to attach a `LintFix` to a violation.

## [1.0.6] - 2026-04-10

### Added
- Per-subdirectory index pages with breadcrumb navigation when serving directories recursively (`all2md serve --recursive`)
- Batch conversion examples added to CLI help output for discoverability

### Fixed
- PDF conversion crash when PyMuPDF detects empty tables (tables with no cells)
- `view --no-wait` deleting the temp file before the browser could load it

### Changed
- Default document author is now set to "all2md" when not otherwise specified by the source document
- Auto-release CI workflow: tag pushes now run CI checks then publish to PyPI automatically
- Bumped `codecov/codecov-action` from 5 to 6 and `actions/setup-python` from 5 to 6

## [1.0.5] - 2026-04-08

### Added
- `--no-wait` flag for the `view` command for non-interactive use

### Fixed
- Create missing list styles when rendering DOCX with custom templates

## [1.0.4] - 2026-03-25

### Added
- ArXiv submission package generator (`all2md arxiv`) — converts any supported document format into a complete ArXiv-ready LaTeX submission archive (`.tar.gz` or directory) with extracted figures and optional `.bib` bibliography
- Pre-built [Agent Skills](https://agentskills.io) — 6 focused skill files (`all2md-read`, `all2md-convert`, `all2md-generate`, `all2md-grep`, `all2md-search`, `all2md-diff`) that teach AI coding assistants (Claude Code, Cursor, Windsurf) how to use all2md. Install with `all2md install-skills`
- Optional `pymupdf-layout` integration for GNN-based PDF layout analysis — classifies text blocks by semantic role (title, section-header, caption, footnote, etc.) for improved reading order and structure detection. Install with `pip install "all2md[pdf_layout]"`

### Fixed
- CLI renderer options (e.g. `--docx-renderer-template-path`) were silently dropped during format filtering, causing renderer-specific flags to have no effect

## [1.0.3] - 2026-03-16

### Added
- Flow layout engine for Markdown-to-PPTX rendering with template placeholder reuse and inherited built-in styles
- H1-to-Title promotion for Markdown-to-DOCX rendering

### Fixed
- HTML renderer anchor links now use GitHub-style heading IDs (`id="introduction"` instead of `id="introduction-1"`), so `#ref` links resolve correctly
- PPTX flow layout no longer overlaps template placeholders; HTML comments route to speaker notes
- `--collate --out` now writes the target format (e.g. DOCX) instead of raw Markdown
- Sphinx documentation build warning from malformed `.. deprecated::` directive
- Stale mypy `type: ignore` comments across pptx renderer, title promotion transform, and archive parser
- Flaky `test_detect_latin1` marked as `xfail` (chardet Latin-1 detection unreliable across platforms)

### Changed
- Upgraded to Black 26.x and pinned version (`~=26.1`) to prevent CI/local formatting drift
- Pre-commit format-sync hooks now use `uv run` for Windows compatibility
- `options=` accepted as deprecated alias for `parser_options` in `to_markdown()`; unmatched kwargs now warn

## [1.0.2] - 2026-02-27

### Fixed
- PPTX flow layout overlapping template placeholders
- HTML comments in PPTX now route to speaker notes

## [1.0.1] - 2025-12-18

### Added
- Softbreak parsing and DOCX CodeBlock styling support
- Dependency-aware file filtering for shell completions

### Fixed
- Diff CLI args renamed to original/modified for clarity
- CLI processor refactoring and PDF parsing internals split out
- Broken test from CLI help text change
- mypy type issue from merging lost branch

### Changed
- Refactored CLI processors and split PDF parsing internals

## [1.0.0] - 2025-10-29

#### Core Features
- Universal document conversion library supporting bidirectional transformation between various formats and Markdown
- AST-based (Abstract Syntax Tree) pipeline for consistent document manipulation across all formats
- Smart dependency management with format-specific optional dependencies
- Security-conscious design with SSRF protection and archive validation

#### Supported Input Formats (Parse to AST/Markdown)
- **Office Documents**: PDF, DOCX, PPTX, RTF, ODT, ODP, ODS, XLSX
- **Web & Markup**: HTML, MHTML, Markdown, reStructuredText, AsciiDoc, Org-Mode, MediaWiki, Textile, BBCode, DokuWiki
- **Email**: EML, MBOX, MSG (Outlook), PST/OST (Outlook archives)
- **E-books**: EPUB, FB2, CHM
- **Data & Code**: CSV/TSV, Jupyter Notebooks (.ipynb), OpenAPI/Swagger, 200+ source code languages
- **Archives**: ZIP, TAR, 7Z, RAR and other archive formats
- **Other**: LaTeX, plain text

#### Supported Output Formats (Render from AST/Markdown)
- **Markdown**: Multiple flavors (GFM, CommonMark, etc.)
- **Office**: DOCX, PPTX, PDF, ODT, ODP
- **Web**: HTML, RTF
- **Markup**: reStructuredText, AsciiDoc, Org-Mode, MediaWiki, Textile, DokuWiki, LaTeX
- **Data**: CSV, Jupyter Notebooks (.ipynb), AST JSON
- **Templates**: Custom Jinja2 templates for any text-based format
- **Plain text**

#### MCP Server Integration
- Built-in Model Context Protocol (MCP) server for AI assistant integration
- Smart auto-detection of input sources (file paths, data URIs, base64, plain text)
- Section extraction by heading name for targeted reading
- Security features including file allowlists and network controls
- Support for vision-enabled models with base64 image embedding

#### PDF Features
- Advanced table detection and extraction
- Multi-column layout analysis
- Intelligent header/footer removal
- OCR support for scanned documents (via Tesseract)
- Page range selection
- Configurable text extraction powered by PyMuPDF

#### Transform System
- Built-in transforms:
  - `remove-images`: Strip images from documents
  - `remove-nodes`: Remove specific node types
  - `heading-offset`: Adjust heading levels
  - `link-rewriter`: Rewrite URLs with patterns
  - `text-replacer`: Find and replace text content
  - `add-heading-ids`: Generate heading IDs for anchors
  - `remove-boilerplate`: Strip common boilerplate content
  - `add-timestamp`: Add conversion timestamp metadata
  - `word-count`: Add word count metadata
  - `add-attachment-footnotes`: Add footnotes for attachments
- Extensible plugin system for custom transforms via entry points

#### CLI Features
- Multi-file and directory processing with recursive mode
- Parallel execution for batch conversions
- Directory watching for automatic conversion
- stdin/stdout piping support
- Format-specific options exposed as CLI flags
- Progress bars and rich terminal output
- Preset configurations for common workflows
- Transform application from command line

#### Python API
- Simple `to_markdown()` function for quick conversions
- `convert()` function for format-to-format conversion
- `to_ast()` and `from_ast()` for AST manipulation
- Type-safe configuration with dataclass-based options
- Programmatic transform pipeline application
- Direct AST node manipulation for advanced use cases

#### Template System
- Jinja2 template renderer for custom output formats
- Example templates included:
  - DocBook XML
  - YAML metadata
  - ANSI terminal output
  - Custom outlines

#### Developer Features
- Comprehensive test suite with pytest markers (unit, integration, e2e, format-specific)
- Property-based testing with Hypothesis
- Golden/snapshot testing with Syrupy
- Type checking with mypy and custom type stubs
- Code quality enforcement with Ruff
- Pre-commit hooks
- Extensive documentation with Sphinx
- Entry point system for third-party plugins

#### Documentation
- Comprehensive README with examples
- API documentation with Sphinx
- Format-specific guides
- Security and threat model documentation
- Plugin development guide
- MCP server configuration guide
- Transform system documentation
- Contributing guidelines

### Security
- SSRF protection for remote resource fetching
- ZIP bomb detection and prevention
- Path traversal protection in archives
- Network security controls with allowlists/blocklists
- HTML sanitization with configurable policies
- URL validation and sanitization

### Technical Details
- Python 3.10+ required
- Hatchling build backend
- MIT License
- Comprehensive type hints throughout codebase
- NumPy-style docstrings
- Modular architecture with clear separation of concerns

[Unreleased]: https://github.com/thomas-villani/all2md/compare/v1.21.0...HEAD
[1.21.0]: https://github.com/thomas-villani/all2md/releases/tag/v1.21.0
[1.20.0]: https://github.com/thomas-villani/all2md/releases/tag/v1.20.0
[1.19.0]: https://github.com/thomas-villani/all2md/releases/tag/v1.19.0
[1.18.1]: https://github.com/thomas-villani/all2md/releases/tag/v1.18.1
[1.18.0]: https://github.com/thomas-villani/all2md/releases/tag/v1.18.0
[1.17.0]: https://github.com/thomas-villani/all2md/releases/tag/v1.17.0
[1.16.0]: https://github.com/thomas-villani/all2md/releases/tag/v1.16.0
[1.15.1]: https://github.com/thomas-villani/all2md/releases/tag/v1.15.1
[1.15.0]: https://github.com/thomas-villani/all2md/releases/tag/v1.15.0
[1.14.0]: https://github.com/thomas-villani/all2md/releases/tag/v1.14.0
[1.13.0]: https://github.com/thomas-villani/all2md/releases/tag/v1.13.0
[1.12.0]: https://github.com/thomas-villani/all2md/releases/tag/v1.12.0
[1.11.0]: https://github.com/thomas-villani/all2md/releases/tag/v1.11.0
[1.10.1]: https://github.com/thomas-villani/all2md/releases/tag/v1.10.1
[1.10.0]: https://github.com/thomas-villani/all2md/releases/tag/v1.10.0
[1.9.0]: https://github.com/thomas-villani/all2md/releases/tag/v1.9.0
[1.8.2]: https://github.com/thomas-villani/all2md/releases/tag/v1.8.2
[1.8.1]: https://github.com/thomas-villani/all2md/releases/tag/v1.8.1
[1.8.0]: https://github.com/thomas-villani/all2md/releases/tag/v1.8.0
[1.7.1]: https://github.com/thomas-villani/all2md/releases/tag/v1.7.1
[1.7.0]: https://github.com/thomas-villani/all2md/releases/tag/v1.7.0
[1.6.0]: https://github.com/thomas-villani/all2md/releases/tag/v1.6.0
[1.5.0]: https://github.com/thomas-villani/all2md/releases/tag/v1.5.0
[1.4.0]: https://github.com/thomas-villani/all2md/releases/tag/v1.4.0
[1.3.0]: https://github.com/thomas-villani/all2md/releases/tag/v1.3.0
[1.2.0]: https://github.com/thomas-villani/all2md/releases/tag/v1.2.0
[1.1.3]: https://github.com/thomas-villani/all2md/releases/tag/v1.1.3
[1.1.2]: https://github.com/thomas-villani/all2md/releases/tag/v1.1.2
[1.1.1]: https://github.com/thomas-villani/all2md/releases/tag/v1.1.1
[1.1.0]: https://github.com/thomas-villani/all2md/releases/tag/v1.1.0
[1.0.6]: https://github.com/thomas-villani/all2md/releases/tag/v1.0.6
[1.0.5]: https://github.com/thomas-villani/all2md/releases/tag/v1.0.5
[1.0.4]: https://github.com/thomas-villani/all2md/releases/tag/v1.0.4
[1.0.3]: https://github.com/thomas-villani/all2md/releases/tag/v1.0.3
[1.0.2]: https://github.com/thomas-villani/all2md/releases/tag/v1.0.2
[1.0.1]: https://github.com/thomas-villani/all2md/releases/tag/v1.0.1
[1.0.0]: https://github.com/thomas-villani/all2md/releases/tag/v1.0.0
