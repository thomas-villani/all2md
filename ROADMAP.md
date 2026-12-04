# all2md Roadmap

> A living plan for where `all2md` goes next. Nothing here is committed until it is a
> pull request; the sequencing is by leverage per effort, and it changes when evidence
> changes it. Shipped work is summarized in one line and lives in `CHANGELOG.md`.

Legend: 🌱 natural next step · 🚀 ambitious · 🌙 moonshot · ⏸️ parked with a reason

## Where we are (2026-12-04)

**v1.21.0** (2026-12-04) is a small release of fixes on **v1.20.0, PDF → Word for
everyday documents** (2026-12-02), and v1.19.0 (2026-11-06) before it:

- **PDF → Word is measured on contracts, reports and forms, and worked down that list.**
  `benchmarks/pdfword` builds documents in Word and exports them to PDF, so the source is
  the truth (#678), with a wide tier of Word documents from elsewhere (#719). Fixed
  against it: paragraph and clause boundaries (#683); headings in documents with few font
  sizes, in bold at the body size, and run in at the head of a clause (#691, #692, #695,
  #740–#742); shaded tables, tables split by a page break and label/value forms (#697,
  #698, #727, #739); running headers and footers, out of the body and into a real Word
  header and footer (#711); footnotes below Word's separator rule as real footnotes
  (#723); and the paper size, margins, fonts, spacing and page breaks (#712–#717).
- **An `.eml` reply chain reads as a thread**: oldest message first, a heading per
  message, read from the HTML body when there is one, with repeated boilerplate shown
  once on request (#755 and its follow-ups).
- **`--math unicode`** reads closer to typeset math and no longer drops parts of a
  formula (#743).
- **Secure by default (1.19, breaking).** A document can no longer copy files from the
  machine into its output, and an RST file can no longer include files or fetch URLs.
  A DOCX template gives its styles, not its text (#670). `serve` is removed (#667). The
  documentation opens on what a reader wants to do (#669).

**v1.21.0** carries the first fixes from the documentation audit of 2026-12-02 (every
page run against v1.20.0): an explicit flag overrides a security preset (#773); a renderer's
`local_files`/`network` options reach the renderer (#774); a named file converts whatever
its extension (#776); transform parameters are accepted quietly and an unknown transform
is reported (#777); a lone heading line is read as Markdown (#778); and the pages people
arrive on are corrected: the upgrade notes for 1.19 and 1.20 (#772), the cheatsheet,
installation, README, security and troubleshooting (#779–#782). It also brings a
change a contributor sent for chunking: the `semantic`, `token` and `char` strategies
cut on word boundaries when `tiktoken` is absent (#687, #784).

The PMC lane's reference is the 2026-10-15 run (`benchmarks/pmc/reference.json`, oracle
v4): attainable recall **98.9%**, novel share **0.40%**. The scheduled run of 2026-11-15
was the second in a row to pass and open no defect, which is the lane's exit criterion.

The PDF side's comparison numbers stand as of v1.15.0 (sealed 103-article holdout, reading
of 2026-08-29): attainable recall **97.3%**, novel share **0.55%** against Docling's 2.05%
and pymupdf4llm's 6.26%, and a **6.2-point** table gap that is all row grouping, where
table work stopped on evidence. What remains open on PDF (#442, #456 step 3, #440's
remainder) is Theme 8 Stage 4 layout reconstruction and is carried there.

**Open issues at this date:** #671 (PPTX, ODT and ODP templates should behave as DOCX
templates do; the behavior for slide decks is undecided) and #693 (`all2md read`: select and
copy text, a resizable outline). Upstream, three pull requests to PyMuPDF are open: #5213 (the
quad-correction cause of the `Table.extract()` regression), #5262 (text hidden by a clip
path) and #5292 (tables on rotated pages).

## Next

### Next release (1.22)

- **Pages for what 1.19 and 1.20 added** (step 4 of the documentation audit, below).
- **Images inside a paragraph in PDF, PPTX and ODP output**, the most visible of the
  defects the audit found and nothing has fixed.

### Next: measurement and the PDF engine

Carried out of 1.18: none of these blocked it, and each waits on something outside a
pull request.

- 🌱 **Gate the PMC lane on fidelity: its exit criterion is met.** The criterion, written
  2026-08-13, is two consecutive *scheduled* runs that open no new defect issue. The runs
  of 2026-10-15 and 2026-11-15 are those two. What is left is the gate itself: the
  thresholds, shown red once before they are trusted. The PDF heading and paragraph
  changes in 1.20 moved this lane's output, so check the reference against a fresh run
  first.
- **Decide whether `block_structure_similarity` can be gated.** Its redefinition (#256) now
  has its controls on the born-digital lane: wrong-page gap 0.50 (was 0.10) and a 0.22 drop
  when half the content is deleted (it used to rise), but under 0.01 when a page's blocks
  are reversed, since order is `reading_order_similarity`'s job. What is left is a
  threshold and which lanes it applies to.
- **PyMuPDF 2.0.** 2.0 bundles `pymupdf-layout` and installs its table hook on import, so
  `auto` would always turn layout analysis on; its `Table.extract()` splits decimals and,
  on rotated pages, drops the spaces between words. Evaluated in #625 and the #627 draft:
  OmniDocBench is unchanged; on PMC the only regression is the rotated-page article. To
  lift the cap: the upstream fix (offered as PyMuPDF pull requests #5213 and #5292, both
  open), a decision on what `auto` means (layout on is far better
  on tables, figures and headings, and ~15× slower on small files), re-records of both
  lanes, and moving the benchmark modules off `import fitz`.

### Now: reading and editing documents in the terminal (Theme 5)

The README now leads with `rcat`, and a class of tools exists only to do this (doxx for
`.docx`, glow and mdcat for Markdown). Decided 2026-10-05 and 2026-10-06, in this order,
design in `docs/plans/terminal-viewer.md`:

1. ✅ **A terminal renderer from the AST.** rich renderables built from the nodes
   themselves, no Markdown string between; `--rich` switches to it (#580 for a whole
   document; `--extract`, `--outline`, `--slice` and the line windows in #581), and
   `--to terminal` writes it. Needs no new dependency. Preceded by #578 and #579, which
   gave admonitions a single metadata key and read GitHub alerts.
2. 🌱 **An interactive viewer on Wijjit**, as `all2md read` (or `rcat -i`). ✅ Built: a
   `ContentView` body, an outline that jumps to headings, the links on screen, a status
   bar and the keys panel, with default and vim key presets (#596, #598, #603); a
   **directory browser** for a folder, a glob or several files (#604). A `tui` extra,
   Python 3.11+ only, since Wijjit needs it; tested headless in CI. Wijjit's gaps were
   fixed upstream first (wijjit #69–#73, in 0.1.2; #94 is open). Links are never launched
   by the viewer: in-document links and footnotes jump, external targets are shown and
   copyable, and a click opens one only when `--clickable-links` allows it (#608). Math
   can be shown as Unicode text with `--math unicode` (#609). Still to do:
   - **relative links to other local documents** open in the viewer, contained to the
     directory given or the file's folder, and tried by hand before they are pushed;
   - **selecting and copying text**, and **an outline pane that can be resized** (#693),
     both through what Wijjit already offers;
   - **display math laid out in two dimensions** under `--math unicode` (fractions,
     limits), decided as its own pull request after #743.
3. 🌱 **A terminal editor on Wijjit**, as `all2md edit --tui`: Wijjit's `CodeEditor` with
   a live preview from the viewer's layout, saving through the same code as the web
   editor. Starts with a spike (large files, find and replace, prose wrapping, control
   characters, keys, lossy round trips).
4. **Search** in the viewer, best done upstream in Wijjit's `ContentView`.
5. **Images** through the Kitty, iTerm2 and Sixel protocols, with Wijjit's half-block
   `ImageView` as the fallback.

### Now: the outward push (Theme 5)

Mostly writing, so it interleaves with the engineering rather than occupying a batch.
Started 2026-10-06 after being deferred by three engineering batches. The pieces, in
order:

- ✅ **MCP Registry listing**, prepared: `all2md mcp` (#584), a release-workflow job that
  publishes `server.json` (#586), and an `[mcp]` extra that is a working server (#588).
  Live since the 1.17 release.
- ✅ **GitHub Marketplace** for the quality-gate action: decided yes (#186), docs rewritten
  for a reader arriving cold (#587). The 1.17.0 description was over the Marketplace's
  125-character limit (#620); the listing goes out with 1.18.0.
- ✅ **Glama listing** for the MCP server: a `Dockerfile` that runs it and a `glama.json`
  (#682, in 1.20.0). The image is for that listing; Docker for benchmarks stays parked.
- Upstream-sharing the OCR-gate calibration to pymupdf4llm, whose defaults auto-OCR
  born-digital pages, the exact misfire class the PMC lane measures and gates.
- The announcement itself, with `docs/source/benchmarks.rst` as the artifact: every figure
  beside the control that could falsify it.
- Fillers if the moment wants something new: the RAG-framework loader adapters (Theme 1,
  about a day each), the chunking tutorial, rich `--help` by default.

### Now: docs that match the code

The landing page leads with the tasks people come for since 1.19 (#669). The audit of
2026-12-02 then ran every documented command and example against v1.20.0. It found the
pages mostly sound and the drift concentrated in three places: the 1.19 and 1.20 behavior
changes appeared on no guide page, the entry pages carried commands that no longer ran,
and several documented features did not work. The order, agreed 2026-12-02:

1. ✅ **Upgrade notes** for 1.19 and 1.20 where people will look (#772, #775).
2. ✅ **The code that contradicted its own docs**: preset precedence (#773), renderer
   option routing (#774), named files of any extension (#776), transform parameters
   (#777), a lone heading line (#778).
3. ✅ **The pages people arrive on**: cheatsheet, installation, README, security,
   troubleshooting (#779–#782).
4. 🌱 **Pages for what 1.19 and 1.20 added**: PDF → Word (what to expect, and how to check
   a result), `.eml` threads, `grep`, `--math unicode`.
5. **The pages not yet touched**: the `cli.rst` reference sections (exit codes,
   precedence, the presets table, flags that do not exist), then the extension guides
   with examples that run (AST, plugins, architecture, integrations), templates, static
   sites, attachments, configuration.
6. **Run the documented Python examples in CI**, so this drift is caught when it is
   made, and stop suppressing autodoc import errors.

**Defects the audit found and nothing has fixed yet**, each its own small pull request:

- Images: the PDF, PPTX and ODP renderers never draw an image that sits inside a
  paragraph, which is every Markdown image, and log nothing; `arxiv` packages no
  figures; `--assets-layout` is never read, and `--zip` with saved attachments leaves
  the images outside the archive; MCP `save_document_from_markdown` cannot embed an
  image from its own workspace.
- Paths and batches: any `..` in `--output-dir` or `--attachment-output-dir` is treated
  as traversal; a batch to `--output-dir` overwrites outputs that share a stem;
  `--output-extension` works only with `--watch`.
- Configuration: renderer options take no `ALL2MD_*` environment variables;
  `ALL2MD_DISABLE_NETWORK` given an unrecognized value is read as false without a
  warning; `config validate` accepts unknown keys; `all2md read` ignores its
  environment variables.
- Commands: `batch --help` starts the wizard and `config --help` errors; `lint --fix
  --dry-run` reports changes as applied; a `pages` list past the end of a PDF errors
  where a range clips.
- Detection: a `#` heading followed by a paragraph, on stdin, is still read as plain
  text (#778 fixed the lone line only).

### PDF → DOCX fidelity (Theme 2): instruments 3 and 4 remain

"Make this PDF an editable Word document" is the most-requested conversion in the wild, a
path `all2md` technically supports, and until this batch nothing measured it. Its fidelity
is the product of the PDF parse, improved through the comparison arc, and a DOCX-renderer
half that had no instrument at all. `benchmarks/roundtrip --via docx` scores
`md → docx → md` on synthetic documents, not whether a two-column paper with figures and
tables becomes a usable Word document. The DOCX batch was the prerequisite: an
instrument that re-reads our own DOCX output through our own parser blames the renderer
for every parser defect, and the parser has now been through a defect stream (the
LibreOffice corpus's reader gaps, text boxes and nested tables among them, closed in
v1.16.0).

Instruments, cheapest first. Each is a step; the first two are the batch's spine.

1. ✅ **Re-parse scoring** (#521). Convert the PMC corpus's PDFs to DOCX, parse the DOCX
   back with our parser, run the existing JATS oracle on that AST. The delta against the
   direct PDF → AST reading isolates renderer loss with zero new ground truth. Manual, by
   decision: no CI step. Its first reading's ledger is worked (see "Where we are"), and a
   second full reading of the development corpus (2026-10-01) confirmed the fixes together.
2. ✅ **Word as the write-side oracle** (`benchmarks.pmc word`). A hidden Word reads the
   converted document back through its own object model: do headings reach the navigation
   pane, do lists number, do tables survive as tables. This is the check the re-parse
   cannot do, because our parser and renderer can agree on a reading Word rejects. Each
   loss is split by who lost it: Word only, our parser only, or both. Windows-only and by
   hand; readings are dated in `benchmarks/pmc/README.md`. The first reading (2026-10-03)
   found four renderer defects our parser hides, all fixed in v1.16.0: adjacent tables
   joined into one (#562), every bullet list was one list to Word (#563), every document
   opened in Compatibility Mode (#561), and captions carried no `SEQ` field (#564).
   Headings, list numbering, links and pictures were clean.
3. **Visual A/B.** `wordlive export-pdf` renders the converted DOCX through Word; compare
   page images against the source PDF. Layout fidelity judged on Word's rendering.
4. **The incumbent baseline.** Word opens PDFs itself, through its reflow importer, and it
   is drivable over the same COM channel. Score Word's own import on instruments 1–3 on the
   comparison lane's terms: defaults, dated readings, prepared to lose a column.

5. ✅ **Contracts, reports and forms** (`benchmarks/pdfword`). Most people converting a PDF to Word
   don't have journal articles, and the PMC instruments measured layout analysis and extracted
   images, which a default install doesn't have. Word builds 13 scripted documents and exports
   them to PDF, so the source is the truth; ours and Word's importer are scored on it. This also
   covers instrument 4's structure half. The first reading (2026-11-04) kept the words and lost
   the structure. Done since, after v1.19.0: clause and paragraph boundaries (#683), and
   headings, from documents with few font sizes (#691; the lane's headings 12 → 38 of 52)
   to section titles set in bold at the body size (#692) and run in at the head of a
   clause (#695), measured on 120 CUAD contracts as well (11 → 1,229 headings).
   Done in v1.20.0: shaded tables, tables split by a page break and label/value forms
   (#697, #698, #727, #739); running headers and footers (#711); footnotes (#723); page
   size, margins, fonts, spacing and page breaks (#712–#717); and a wide tier of Word
   documents from elsewhere (#719), on which run-in titles became headings only when
   numbered as a section (#742).
   **Next:** heading work is at diminishing returns. On the wide tier we match about half
   of Word's headings, and most of the rest are heading styles formatted like body text,
   concentrated in three documents; a rule for short lines opening with a multi-level
   number was measured and rejected. The axes left are tables (borderless ones above
   all), lists, and page count. Then test reading PDF structure tags, and a vision model
   for borderless tables, against this lane. Parked: a list of common section names,
   which would have to be measured on a tier it was not built from; ranking bold titles
   by numbering depth; titles set in capitals without bold (`ARTICLE I`).

Known gaps to state before the first reading rather than discover after it:

- The DOCX renderer's section, column and floating-figure support is unprobed. A
  two-column source rendered as one column is a legitimate default and should be
  documented as one, not scored as a loss.
- PDF footnotes are found where Word's short separator rule sets them off (#723), and
  become real Word footnotes. Notes set off any other way are still body text.
- Figures: the PDF parser emits `Figure` nodes with bound captions since v1.13.0.
  Instrument 2's answer: every picture arrives and every caption carries Word's Caption
  style (#524) and, since #564, a `SEQ` field, so Word numbers them.
- Tables: the renderer already lays out colspan and rowspan (`_layout_table_grid`). The
  PDF side's row-grouping residue will show up here as the same 6.2 points and must not
  be re-chased under a new name.

Decided: the re-parse lane stays a manual ledger, as the DOCX lane did. Still open: whether
Word's import is worth publishing as a comparison column at all, given that it is a
different product with a different goal.

### Alongside: inbound formats (Theme 4)

Three format families, chosen 2026-10-01 for value per effort (man pages, `.doc` and `.ppt`
shipped in v1.16.0; XPS/OXPS, MOBI and mdoc remain): man pages, the formats
PyMuPDF already opens, and legacy binary Office. Each is a run of small PRs that touches
none of the PDF → DOCX work, so they interleave with it. Decided 2026-10-03: everything
stays pure Python on the standard library where it can. There is no LibreOffice backend,
no `olefile` dependency and no new install extra.

1. ✅ **OLE routing** (#548). One shared detector reads the compound file's root stream
   names (`WordDocument`, `PowerPoint Document`, `Workbook`, `__substg1.0_*`) and routes
   each to its parser, or to a clear unsupported-format error, instead of the Outlook
   parser claiming the OLE signature outright. Real `.msg` files, which had all been
   failing on `message_id`, read again (#549).
2. ✅ **Man pages, both directions.** The man(7) parser (#550) and renderer (#553), and
   `--via man` in `benchmarks/roundtrip` (#554): 36 cases pass, and the 3 expected
   failures are what man cannot express (footnotes, raw HTML). Review fixes:
   #555, #557–#560. Gzipped pages read through the archive fix (#551). Still to do:
   **mdoc(7)**, the BSD macro set, and later a corpus lane with `mandoc -T markdown` as
   the independent oracle.
3. **XPS and OXPS through the PDF pipeline.** The parser hardcodes `filetype="pdf"` on
   stream input; parameterizing it makes each format a thin subclass with no new
   dependency. **MOBI** (decided): we unpack it ourselves, PalmDB records and PalmDOC
   LZ77 decompression, and hand the HTML inside to the HTML parser. PyMuPDF lays
   reflowable text into pages and loses the headings.
4. **Legacy `.doc` and `.ppt`, native, in fidelity tiers.** The bar for shipping `.doc`
   (decided) is all the extractable text, not DOCX-level fidelity.
   - ✅ **CFB stream reader** (#565): `utils/cfb.py` reads every stream, regular and
     mini, v3 and v4. Every chain and size is checked against hostile files, and every
     stream of Word, PowerPoint and Outlook files reads byte for byte as `olefile` reads
     it.
   - ✅ **`.doc` tier 1** (#566): all the text through the piece table, with:
     - footnotes and endnotes, and comments with their author;
     - text boxes, and optionally headers and footers;
     - field results, with `HYPERLINK` as links;
     - tracked deletions hidden;
     - summary-information metadata.

     On 191 LibreOffice corpus files saved as `.doc` by Word, the words read match
     the `.docx` parse except 99 of 9,906, every one explained (equations, generated
     list labels, unreferenced footnotes).
   - ✅ **`.ppt` tier 1** (#568): slide text atoms through `Current User` →
     `UserEditAtom` → persist directory, with the same oracle against `.pptx` twins.
   - ⏸️ **`.doc` tier 2, parked for later:** headings (paragraph styles through the
     STSH, built-in style ids being language-independent), real tables (`fInTable`/
     `fTtp` from the paragraph properties, since a cell end and a row end are the same
     `\x07` without them), lists and their numbers, and bold/italic. The character-run
     reader tier 1 uses for deletions is the start of it. Until then, a table's cells
     read as one paragraph each, and no text is lost. Tier 3 is images.

   The oracle comes free: the scratchpad check saves corpus `.docx`/`.pptx` files as
   `.doc`/`.ppt` with Word and scores each parse against its twin's. It is worth turning
   into a `benchmarks/` lane when tier 2 starts.

### Then: Theme 8 Stages 2–3, positional fidelity

The largest remaining bet, deferred three batches running on the same leverage argument.
Stage 1 is substantially shipped. Stages 2 and 3, decoupling the OCR contract and then
node-level provenance, are the RAG-trust differentiator, and structured extraction stays
queued directly behind Stage 3 because a typed field that can cite its page and bbox is
the version nobody else ships. Detail in the Theme 8 section.

---

## Vision

`all2md` is a universal document ↔ Markdown engine with an AST core, a transform pipeline,
50+ parsers and renderers, search, diff, lint, an MCP server, and three external
ground-truth lanes that score it honestly. The next chapter turns that into **the default
substrate for getting documents into and out of LLM workflows**: best-in-class fidelity,
measured, at the scale of real corpora.

Three bets: the quality ratchet (shipped v1.10.1, every harness gates CI), **positional
fidelity** (Theme 8, the single thread that makes RAG citations real), and async and
scale (Theme 3, pulled forward only when a real user needs it).

---

## Theme 1 — RAG-native output

Shipped: `all2md chunk` with eleven strategies and provenance records (v1.8.0),
`llm-minify` (v1.3.0), `--slice` paging (v1.7.1), the `--extract` selector.

- 🚀 **Node-level provenance on every output node** — page, bbox, char offset — so an
  answer can cite exactly where it came from. The geometry has to survive the parsers
  first; tracked as Theme 8 Stage 3.
- 🚀 **Structured extraction** — `all2md extract doc.pdf --schema invoice.json` → typed,
  schema-validated JSON. Document → data, not prose. The biggest unstarted user-visible
  item on the board, sequenced behind Theme 8 Stage 3 so that a field can cite its source.
- 🌱 **Token-budget conversion** — "fit this 400-page PDF into 100k tokens" with
  section-aware elision rather than uniform minification.
- 🌱 **Chunking workflow tutorial** — one `docs/source/chunking.rst` walking chunk → embed
  → retrieve, strategy by document shape, and reading provenance back. No library change.
- 🚀 **Loader adapters, two tiers.** RAG-framework adapters (LangChain `BaseLoader`,
  LlamaIndex `BaseReader`, Haystack `@component`) are thin, a day each, and commodity until
  provenance lands; `metadata` is a plain dict, so they can be enriched later without an
  API break. The training-corpus preprocessor (sharded Parquet / WebDataset / TFRecord,
  `Dataset` wrappers) is the higher-value tier for the ML crowd, and the one that makes
  Theme 3's process-pool work pay.

---

## Theme 2 — Conversion fidelity

Shipped: round-trip scoring and the conversion optimizer (v1.9.0); the CI ratchet over
`roundtrip`, `startup`, `corpus` and the generative fuzzer (v1.10.1); the OmniDocBench raster
lane (v1.11.0); the PMC born-digital lane and its first defect stream (v1.12.0); the figure
pipeline and table admissions (v1.13.0); the head-to-head comparison lane and the column,
equation and table fixes it drove (v1.14.0); the DOCX lane, its defect stream, the PMC
oracle audit, the heading measure and the table diagnosis (v1.15.0).

- 🌱 **PDF → DOCX fidelity** — the next batch; see **Next**.
- 🚀 **Math support** — coverage, not existence: DOCX math is covered both ways (the
  renderer writes Word equations, #641, and the parser reads every OMML structure Word
  builds back as LaTeX, round trip tested against the renderer). PDF equation regions are isolated and de-emphasised since v1.14.0 but their
  sub- and superscripts are not reconstructed. Neither external lane can grade it:
  OmniDocBench's formula pages are rasters and PMC's JATS records MathML the page never
  prints. The instrument is an **arXiv lane**: arXiv's own LaTeXML HTML as truth beside
  the arXiv PDF, probed and viable (real colspan tables, MathML, section nesting, and
  numbered headings that dissolve the heading-control problem). Never parse the `.tex`.
- 🌱 **Script coverage** — every corpus here is English, so a change that deleted all CJK,
  Cyrillic and Arabic content would score perfectly on every lane. The `numFmt` audit
  showed the blind spot already lives in a parser, not only in the corpora: 41 of the 46
  numbering formats Word writes were unrecognized and almost all were CJK, Hebrew and
  Arabic. Until a non-Latin corpus exists (M6Doc is the candidate), write cross-script
  tests rather than reading the benchmarks as coverage.
- 🌱 **Heading recovery** — all three tools lose about a fifth of section headings to
  prose. The triage on our side found 74 run-in headings at 0% recovery and 47 whose bold
  run stops short of the heading text. Bold titles at the body size (#692) and run-in
  titles (#695) took the PMC development corpus's heading recall, layout analysis off,
  from 23.4% to 41.5% with precision held (51.9% → 54.2%) and no heading lost, measured
  precision first. What remains is mostly headings that differ from prose in nothing but
  position, and front-matter labels the JATS truth does not count.
- 🌱 **"Omni-flavor" viewer** — make `view` render the union of Markdown
  dialects. Verified gaps, each currently shown as literal text: raw HTML blocks escaped
  in the viewer (the HTML renderer's default is `escape` and `view` never overrides it;
  render under `sanitize` with an allowlist, the biggest win), GFM alerts, heading
  attributes leaking into slugs, Pandoc inline footnotes and fenced divs, kramdown IAL,
  wikilinks, emoji shortcodes, abbreviations. Footnotes render but with raw labels, no
  hover preview, and no footnote/endnote distinction. Each syntax is a small mistune plugin
  under the existing `parse_*` option pattern; the viewer fixes ship first.
- 🌱 **Corpus-level optimizer mode** — `all2md optimize` tunes one document; a mode that
  tunes over `benchmarks/corpus/` to improve shipped defaults is the concrete step toward
  Theme 7's self-improving converters.
- 🌱 **Widen the fuzzer's node coverage** — the generative strategy builds 19 of 34 AST
  node types; footnotes, definition lists, math, marks and sub/superscript are unreachable
  at any example count, and `benchmarks/roundtrip` has found real bugs in exactly those.
  One node-type group per PR, footnotes first. This is not the same request as raising
  `max_examples`, which deepens only shapes already reachable.
- 🌱 **PDF footnote detection** — structural, not textual. Shipped in v1.20.0 for notes
  below Word's separator rule (#723); journals and other layouts remain, in Theme 8
  Stage 4.
- ✅ **DOCX reader: text boxes and nested tables** — the two largest losses the
  LibreOffice-corpus sweep found (see **Next**), both read now; nested tables are capped
  at 30 levels against hand-crafted files.
- ⏸️ **`docx-plus` adoption** — evaluated 2026-08-04, and every item it was to supply
  (tracked changes, fields, style-inherited numbering, effective formatting) has since
  shipped in-tree. Not adopted; revisit only if a new reader gap names it.
- ⏸️ **Tables against Docling** — closed on evidence (v1.15.0). The 6.2-point gap is row
  grouping, a model-class difference; a learned row-grouper was measured and cannot replace
  the hand rules (they sit outside a logistic regression's whole held-out frontier). Do not
  reopen without a mechanism, not a heuristic.

---

## Theme 3 — Async and scale

**Decision, standing:** the synchronous core stays the source of truth; async is a thin
edge. The core is CPU-bound C extensions (PyMuPDF, python-docx, openpyxl, OCR) with no
awaitable API, and the genuine I/O is a thin remote-asset edge. An async-native core would
pay the full function-color tax for zero throughput and could not nest inside Jupyter or
our own FastMCP loop; duplicate sync and async implementations only pay off when the core
is I/O. Shape when it is needed: `ato_markdown` / `aconvert` over `asyncio.to_thread`, an
`httpx.AsyncClient` path in `network_security`, and deferred remote-asset resolution with
`asyncio.gather` as the one user-visible win. Batch stays `ProcessPoolExecutor`.

- ⏸️ **Async facade** — off the numbered list since 2026-08-13; it becomes urgent exactly
  when the server/MCP story or multi-worker training-corpus loading finds a real user.
- 🚀 **Deferred asset resolution** — parse to placeholders, resolve remote assets
  concurrently, finalise. Turns N serial fetches into one batch for asset-heavy HTML.
- 🚀 **Parallel batch engine v2** — resume, a failure manifest, as-completed progress.
- 🌱 **The folder server on the persistent conversion cache** — `view DIR --cache` parses
  through the fingerprinted on-disk cache (#647), but rendered pages still live in the
  server's own in-process cache.
- 🌙 **WASM build** — in-browser, privacy-preserving conversion via Pyodide or a Rust core.

---

## Theme 4 — New formats and domains

- 🌱 **XPS/OXPS, MOBI, mdoc** — the rest of the inbound batch (man pages and legacy
  `.doc`/`.ppt` shipped in v1.16.0); see **Next**.
- 🌱 **More inbound formats**, roughly cheapest first: `.xls` (`xlrd` 2.x still reads it,
  and it slots into the OLE routing table), SRT/VTT subtitles, chat exports (Slack,
  Discord, Telegram, WhatsApp, whose timestamps follow the phone's locale), Notion and
  Confluence exports, draw.io and Visio → Mermaid, Numbers then Pages (from
  `numbers-parser`'s reverse-engineered IWA schemas, which drift between iWork
  versions), and OneNote (Graph API first; a local `.one` reader only on demand, the
  format being intricate and Python having no structural parser for it).
- 🌱 **Cloud input sources** — `all2md s3://bucket/key.pdf`, `gdrive:<id>`, Azure Blob,
  reusing the remote-input plumbing HTTP(S) already has. Each backend an optional extra;
  Google Docs via the export API so format detection stays honest.
- 🌱 **Scientific-document lint profile** — the profile mechanism exists (`accessibility`,
  `prose`); the net-new rules are figure and table numbering, caption presence,
  cross-reference integrity, IMRaD ordering, acronym defined on first use. The PMC and
  arXiv corpora are the documents these rules are for.
- 🚀 **Audio and video → markdown** — transcript, chapters, speaker diarization.
  `faster-whisper` (CTranslate2, no torch; PyAV bundles FFmpeg) behind a `transcribe`
  extra modeled on the OCR engines; subtitle tracks already in the container are read
  before anything is transcribed. The costs are a model download on first use,
  non-deterministic output for tests, and CPU speed; diarization needs torch and stays
  a separate engine.
- 🚀 **Spreadsheet semantics** — formulas, named ranges and cross-sheet references, not
  only rendered values.
- 🌙 **Diagram intelligence** — Mermaid renders in `view`/`serve` since v1.8.0; parsing and
  round-tripping Graphviz, draw.io and PlantUML is the gap.

---

## Theme 5 — Ecosystem and distribution

Shipped: one-click `uv` install scripts (v1.8.0), the GitHub Action as a conversion-quality
gate (v1.10.1), `all2md view`/`serve` with mermaid and syntax highlighting, `all2md mcp`.

- 🌱 **The outward push** — see **Next**.
- 🌱 **Reading documents in the terminal** — the AST-native terminal renderer (shipped),
  then an interactive viewer and an editor on Wijjit; see **Next** and
  `docs/plans/terminal-viewer.md`.
- 🌱 **Rich `--help` by default** — `rich-argparse` plus one shared parser factory and
  `NO_COLOR` wiring, so every subcommand's help is the color-grouped layout without `--rich`.
- 🚀 **Hosted conversion API** — a freemium endpoint; the backend for a Node client and a
  browser extension, neither of which should be a port (the JS ecosystem has no equivalent
  of our layout analysis or AST, and reimplementing it is a second product).
- 🚀 **pre-commit hook and docs-site generator** on the existing `generate-site` work.
- ⏸️ **Docker** — parked, and not to be restarted without a container-specific reason. Its
  stated purpose was a reproducible benchmark environment; the reproducibility problem was
  the corpus *manifest*, not the environment, and it cuts against the `uv` direction.

---

## Theme 6 — Editing and live workflows

Shipped: the MCP `edit_document` tool with format-preserving write-back (v1.6.0), the
`all2md edit` web editor (v1.1.0).

- 🌱 **A terminal editor** — `all2md edit --tui` on Wijjit, likely more used than the web
  editor; stage 3 of the terminal work, see **Next**.
- 🌱 **CLI edit commands** — insert, replace, delete; then table-cell edits and
  programmatic AST patches with undo.
- 🌱 **Element re-routing on conversion** — drop, extract to separate files, or collate
  images and tables to the end, as a conversion-output restructuring rather than only the
  chunker's `--drop-elements`; extend `--extract` to every AST element type.
- 🚀 **Watch-and-sync daemon** — a continuously updated Markdown mirror of a source document.
- 🌙 **Bidirectional editing** — edit the Markdown, regenerate the DOCX preserving the
  corporate template. PDF → DOCX is this grail's one-way half, and `wordlive`'s read-back
  is the oracle it would need.

---

## Theme 7 — Trust, safety and observability

Shipped: document control characters kept out of terminal output (v1.16.1).

- 🚀 **Redaction and PII detection** — flag or strip emails, identifiers and secrets during
  conversion.
- 🌙 **Semantic document graph** — a folder as a queryable graph of entities,
  cross-references and citations.
- 🌙 **Self-improving converters** — log failures, generate fixtures from them, suggest
  fixes. The corpus-level optimizer mode (Theme 2) is the first step.

---

## Theme 8 — Positional fidelity (OCR geometry → provenance → layout)

**The thesis in one line:** everything that makes a document citable is geometry, and we
throw the geometry away. Four items that once sat in Themes 1, 2 and 4 are one dependency
chain: a geometry-carrying OCR result, node-level provenance, layout-aware PDF
reconstruction, and a vision-model fallback. Read separately each looks like deferrable
plumbing; together they are the RAG-trust differentiator and the largest remaining bet.

**Why the obvious scoping is wrong.** "Add an abstraction for plugging in other OCR
engines" is the cheap part and the wrong part. The socket is easy (three entry-point
registries exist to copy; the transforms registry is the model, since it registers its own
built-ins through the public table). But the adapter contract returned a flat `str`, and a
socket on that contract lets you plug in Textract, Azure Document Intelligence or surya and
discard precisely the geometry you are paying them for. The valuable change is the result
type, and that is the same change provenance and layout-aware PDF both need.

**Stages, each independently useful:**

1. 🌱 **A geometry-carrying OCR result** — *substantially shipped (v1.12.0).*
   `ocr_pixmap_layout(...) -> list[OcrParagraph] | None` sits beside the flat contract,
   Tesseract fills it from `image_to_data`, and OCR'd pages no longer collapse to one
   block; per-paragraph bboxes reach the AST through `SourceLocation.metadata['bbox']`.
   Open: granularity is the line rather than the span; Tesseract confidence is read only to
   drop negatives and then discarded; the EasyOCR adapter still flattens, which is what
   keeps `-> str` alive as a fallback. Heading classification on a scan is parked with a
   measurement: ink density is the best signal found (AUC 0.85) but the combined classifier
   scored F1 0.36 against a pre-committed 0.6 bar.
2. 🌱 **Decouple, then socket.** Move the contract to PIL/bytes plus `OCROptions`, hoist
   language detection, pass the target coordinate space in explicitly (the layout path
   reads `page.rect` for its scale factors, so hoisting language detection alone is no
   longer enough), add an `engine_options` passthrough, and *then* add an
   `all2md.ocr_engines` entry-point group. Known blockers: `OCREngine` is a closed
   `Literal` with the choices duplicated in three places; `tesseract_config` and `gpu`
   sit on shared options; OCR is attached to `PdfOptions` only, despite its docstring.
   Actively harmful before stage 1 fixed the contract, cheap after it.
3. 🚀 **Node-level provenance.** Attach (page, bbox, char offset) to output nodes and
   thread them through `all2md chunk` records. This retroactively upgrades the Theme 1
   loader adapters from commodity to "the only loader that can cite a bbox", and the DOCX
   corpus's positional truth records, informational since v1.15.0, become scoreable for free.
4. 🚀 **Layout-aware PDF reconstruction.** The PDF residue lives here: prose interleaving
   around equations (#442), sub- and superscript reconstruction (#456), the precision half
   of gutter crossings (#440), structural footnotes, running header and footer stripping.
   All geometry consumers; all easier once stages 1 and 3 exist. The last two shipped in
   v1.20.0 for documents exported from Word (#711, #723), without waiting for stage 3.
5. 🌙 **Vision-model fallback.** A VLM is another engine returning structured, positioned
   output. Design stage 2 so a VLM adapter is expressible, and it is a plugin, not a rewrite.

Release shape: not invisible. Stage 2 changes a public options surface, 3 adds AST
metadata, 4 alters output. Minor version.

---

## Constraints and negative results worth keeping

These are kept because they are constraints on future work, not history. Each cost real
measurement; do not re-derive them.

- **Demonstrate every gate red before trusting it, including the release gates.** Every
  instrument here has at one point contained a vacuous pass: a green produced by not
  measuring. The Semgrep scan crash-passed for a month; the fuzzer's nightly replayed one
  fixed corpus for months; the lint gate repaired violations in the runner and exited 0.
  A gate shown red once can rot back to green when its dependencies move.
- **Pair a sharp instrument with a noisy one.** The curated round-trip oracle and the
  generative fuzzer; the scripted DOCX corpus and the tracked white papers; the PMC lane's
  gram score and its containment twin. Each is blind where the other sees.
- **Publish every figure beside the control that could falsify it.** On most text metrics
  the highest-scoring converter is one that dumps the raw text layer with no structure at
  all; a score nothing can falsify is not evidence.
- **Recall is blind to order.** Paragraph-swap interleaving read as *exactly zero* recall
  movement while the fix was real. Column work is judged on supported n-grams per page;
  table work on containment beside the gram score, because 69–83% of a truth table's
  5-grams cross a cell boundary and the gram score is mostly an ordering measure.
- **A proxy metric can be blind to its own worst outcome.** The half-empty-row rate is
  *anti*-correlated with row-merge quality, because a section-heading row is legitimately
  half-empty (#448). Price every proxy against ground truth before chasing it.
- **A corpus case names a defect; it does not size one.** One `w:sdt` case asserted one
  loss; probing the wrapper everywhere Word writes it found five, because `python-docx`
  reads direct children in five separate readers. Fix wrappers on the element tree, not at
  a seam.
- **Development corpora burn.** The 110-article PMC set was tuned against on the column
  axis and, it turned out, two table files; it is retained as a second development corpus,
  and the 103-article holdout is sealed mechanically (`test_pmc_holdout_seal.py` fails if
  any tracked file names a held-out article). Never A/B across platforms: a Windows-vs-Linux
  comparison hid ~370 novel n-grams and produced a retracted claim.
- **#442 is not reachable by merge policy.** Both directions measured and rejected; the
  defect is interleaving upstream of paragraph assembly, and 52% of the residue is one
  physics paper. Do not raise `MERGE_THRESHOLD` at it.
- **Excluding rotated text from column detection** moves 25 pages and recovers zero blocks.
- **The GitHub Action lives at this repository's root, not in a separate repo**, so that
  `@v1.15.0` installs all2md 1.15.0: the gate's verdict *is* the library's score, and a
  drifting action version would silently redefine every consumer's threshold. The
  documented pin is a `bump-my-version` target.
- **Docker is parked** (Theme 5) and the **async facade** is off the numbered list
  (Theme 3), each with the reason recorded there.
- **`design/` is gitignored.** One design document was lost that way; designs move
  in-tree (`benchmarks/*/README.md`) before any code depends on them. And never name a
  directory `build/`: ruff, black and mypy all exclude it unanchored, at any depth.
- **The OmniDocBench number grades OCR, not PDF conversion.** Every page is a full-page
  raster, so the raster lane exercises Tesseract plus our plumbing and never the native
  text and table paths. Right instrument for Theme 8; wrong one for "how well do we
  convert PDFs", and the docs must not let it be read that way.

---

## Smaller open items

None blocking.

- **#671** — PPTX, ODT and ODP templates keep the template's own slides or text, where
  a DOCX template gives only its styles since #670. ODT can follow DOCX; what a slide
  template's sample slides are for needs a decision before any code.
- **#693** — `all2md read`: select and copy text, a resizable outline pane.
- **A bold lead-in left in its paragraph** renders word by word (`**Generic**
  **names:**`), because adjacent bold runs split by a space are not joined.
- **OCR the embedded image, not a 200-dpi re-render**, when a page is one full-page image:
  up to 4.3× the pixels for zero detail gain. Speed, not fidelity.
- **Two CI gaps:** `scripts/` is in no type gate, and the Windows leg runs tests but not
  `mypy`, so the `msvcrt` branch has never been type-checked in CI.

---

## Shipped

One line each; `CHANGELOG.md` has the ledger.

- **v1.21.0** (2026-12-04) — the documentation audit's first fixes: a flag overrides a
  security preset, renderer options reach the renderer, a named file converts whatever
  its extension; chunking without tiktoken.
- **v1.20.0** (2026-12-02) — PDF → Word for contracts, reports and forms: headings,
  tables, footnotes, headers and footers, and the page setup; `.eml` reply chains as
  threads; `--math unicode` closer to typeset math.
- **v1.19.0** (2026-11-06) — local files and RST includes closed by default; a DOCX
  template gives its styles, not its text; `serve` removed; the PDF → Word lane; docs that
  open on tasks.
- **v1.18.1** (2026-10-30) — dependency floors for security fixes in brotli and others.
- **v1.18.0** (2026-10-25) — Markdown → Word that keeps footnotes, math, alerts and a
  template's styles; `view` that shows everything and browses folders, retiring `serve`;
  a line-based `grep` with grep's flags; Python 3.11 as the floor.
- **v1.17.0** (2026-10-15) — `all2md read` and the terminal renderer; the MCP server in the
  MCP Registry; the docs-audit fixes; a release pipeline that ships the wheel CI tested.
- **v1.16.1** (2026-10-06) — a document's control characters kept out of terminal output.
- **v1.16.0** (2026-10-05) — PDF → DOCX renderer fidelity from two instruments; the
  LibreOffice DOCX corpus and its five reader gaps; man pages both ways; legacy `.doc` and
  `.ppt` with the standard library; OLE2 routing and real `.msg` files.
- **v1.15.1** (2026-09-18) — PDF numbered lists, and adjacent same-kind lists kept apart
  in RST and AsciiDoc.
- **v1.15.0** (2026-09-16) — the DOCX ground-truth lane and its defect stream to 0 failing;
  the PMC oracle audit; the cross-tool heading measure; the table diagnosis that closed
  table work on evidence; the corrected ground truth that cut the Docling gap to 6.2 points.
- **v1.14.0** (2026-08-27) — the column, equation, figure-placement and table fixes the
  comparison lane drove; the sealed 103-article holdout; attainable recall 94.7% → 98.9%
  on dev and novel share 1.00% → 0.43%.
- **v1.13.0** (2026-08-19) — the PDF figure pipeline (figures get an AST node, captions bind
  to them), born-digital table admissions, the head-to-head comparison lane, and the
  interleaving fix (#405) that closed the text-survival gap to pymupdf4llm.
- **v1.12.0** (2026-08-12) — the PMC born-digital lane, its dozen PDF fixes, Theme 8 Stage 1,
  and the first *published* fidelity figures, each beside its control.
- **v1.11.0** (2026-08-04) — the OmniDocBench lane and baseline; the fuzzer's crash and
  invariant backlog closed.
- **v1.10.1** — the quality and speed ratchet: every harness gating CI, cold start −28%,
  the GitHub Action.
- **v1.9.0** — round-trip scoring, the confidence report, the conversion optimizer, the
  conversion cache, the DOCX and HTML round-trip asymmetries.
- **v1.8.0** — `all2md chunk`, mermaid and syntax highlighting in `view`/`serve`, one-click
  `uv` install.
