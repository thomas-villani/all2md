Supported Formats
=================

all2md ships with a broad range of parsers and renderers that cover everything from enterprise PDFs to
knowledge-base markup and developer archives. This page summarises what each converter does, highlights the
most important options, and points you to the right reference guides for deeper detail.

.. tip::
   Run ``all2md list-formats`` (or ``all2md list-formats --available-only``) to inspect the converters that are
   currently installed in your environment. The command reports missing dependencies, MIME types, and whether the
   format supports parsing, rendering, or both.

.. contents:: Format Families
   :local:
   :depth: 1

Format Matrix
-------------

The table below is generated directly from the converter registry, so it always
reflects the parsers and renderers shipped in this build. **Input** means the
format can be parsed into Markdown/AST; **Output** means the AST can be rendered
to that format. The *Dependencies* column lists the third-party packages a
converter needs (``built-in`` formats need none).

.. include:: _generated_formats.rst.inc

The narrative sections below describe the most important format families in more
detail.

Document & Presentation Formats
-------------------------------

PDF Documents
~~~~~~~~~~~~~

*Parser:* ``PdfToAstConverter`` — *Renderer:* ``PdfRenderer``

Key capabilities:

- Adaptive layout analysis with multi-column detection and ruling/table heuristics
- Optional ML region labelling through the ``pdf_layout`` extra
- OCR for scanned pages, per page rather than per document
- Page filtering, header/footer trimming, and hyphen merging for cleaner prose
- Rich attachment pipeline (save/base64/alt-text) shared with other formats
- Optional word/character counts via :doc:`transforms`

Essentials:

- Options class: ``PdfOptions`` (see :doc:`options`)
- CLI prefix: ``--pdf-*``
- In-depth guide: :doc:`pdf`

.. code-block:: bash

   # Focus on specific pages and collect images locally
   all2md report.pdf \
     --pdf-pages "1-5" \
     --attachment-mode save \
     --attachment-output-dir ./assets/report

Word Documents (DOCX)
~~~~~~~~~~~~~~~~~~~~~

*Parser:* ``DocxToAstConverter`` — *Renderer:* ``DocxRenderer``

- Preserves paragraph, list, and table structure; handles nested styles and runs
- Reads the document as Word shows it. Tracked changes are resolved by policy
  (``revisions``: ``accept`` by default, ``reject``, or ``mark`` to keep both sides with
  deletions struck through and the revision recorded in node metadata); content controls
  are unwrapped; fields such as ``HYPERLINK`` and ``SEQ`` contribute the result Word last
  computed, never evaluated
- Lists keep the numbers and labels Word prints: numbering carried by a paragraph style or a
  list style, every ``w:numFmt`` counter (including CJK, Hebrew and Arabic schemes), start
  and restart values, lists that continue across paragraphs or through table cells, and
  numbered headings (``## 1.1 Definitions``). A label Markdown cannot express (``(a)``,
  ``1.1``, ``03)``) is printed as text at the start of the paragraph
- Comments carry their author, date, anchored text, reply parent and resolved state;
  footnote and endnote bodies keep their formatting, links and lists
- Merged table cells are written once with their span; bold, italic and strikethrough
  carried by a character style are emitted, judged against the paragraph's own weight so
  headings do not gain ``**``
- Display equations and inline OMML convert to LaTeX ``MathBlock`` / ``MathInline`` nodes
- Extracts images or embeds them inline according to ``attachment_mode``
- Renderer supports bidirectional workflows (:doc:`python_api`)

Common options: ``DocxOptions`` (tables, revisions, comments, notes, image handling) and
``DocxRendererOptions`` (default fonts, style mapping, template overrides). The parser is
measured against a Word-generated corpus with independent ground truth, described in
:doc:`benchmarks`.

Word 97-2003 Documents (DOC)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~

*Parser:* ``DocParser``

- Reads the binary format of Word 97 to Word 2003 directly, with the standard library: no
  Word, LibreOffice or extra package. Detected by the ``WordDocument`` stream inside the
  OLE2 container, so a ``.doc`` that is really RTF or HTML still goes to those parsers
- Reads all the text: the body, footnotes and endnotes (as footnote definitions), comments
  with their author, text boxes (after the paragraph that anchors them) and, optionally,
  page headers and footers. Fields contribute the result Word last computed, and a
  ``HYPERLINK`` field becomes a link
- Title, author, keywords and dates come from the document's summary information
- Formatting is not read yet: headings, tables and lists come back as plain paragraphs,
  a table's cells one paragraph each, and images are skipped
- Encrypted documents raise ``PasswordProtectedError``; Word 6 and Word 95 files are not
  supported
- Options: ``DocOptions`` (``include_footnotes``, ``include_endnotes``,
  ``include_comments``, ``comments_position``, ``include_headers_footers``)

PowerPoint Presentations (PPTX)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

*Parser:* ``PptxToAstConverter`` — *Renderer:* ``PptxRenderer``

- Slide-by-slide extraction with optional speaker notes and slide numbers
- Pulls text from shapes, tables, and grouped items; captures alt text for accessibility
- Works well with ``--collate`` to assemble slide decks into long-form markdown

PowerPoint 97-2003 Presentations (PPT)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

*Parser:* ``PptParser``

- Reads the binary format of PowerPoint 97 to PowerPoint 2003 directly, with the standard
  library: no PowerPoint, LibreOffice or extra package. Detected by the
  ``PowerPoint Document`` stream inside the OLE2 container; ``.ppt``, ``.pps`` and ``.pot``
- Follows the edit chain, so an incrementally saved presentation reads as last saved
- Reads each slide's text boxes in drawing order: the title as a level 2 heading, body
  placeholders as bullet lists nested by indent level, other text as paragraphs, and
  hyperlinks as links. Also reads speaker notes and review comments
- A slide number field takes the slide's number; a box holding only a field (the slide
  number or date placeholder) is skipped
- Title, author, keywords and dates come from the summary information, plus ``slide_count``
- Not read yet: character formatting, numbered lists (they come back as bullets), tables
  (each cell is read as a paragraph), pictures and charts. Text that PowerPoint saved as a
  picture, such as WordArt or multi-column text it could not express in the old format,
  is not in the file
- Encrypted presentations raise ``PasswordProtectedError``
- Options: ``PptOptions``, the PPTX parser's (``include_slide_numbers``, ``include_notes``,
  ``comment_mode``, ``slides``, ``include_titles_as_h2``)

OpenDocument Suite (ODT & ODP)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

*Parsers:* ``OdtToAstConverter`` & ``OdpToAstConverter`` — *Renderers:* ``OdtRenderer`` & ``OdpRenderer``

- Full bidirectional conversion support for OpenDocument Text and Presentation formats
- Uses ``odfpy`` to preserve structure, lists, tables, and embedded media
- Parsers extract content while maintaining formatting and document structure
- Renderers support Markdown-to-ODT/ODP conversion for round-trip workflows
- Shares attachment controls and works with ``renderer_options=MarkdownRendererOptions(...)`` for unified formatting
- Ideal companion for LibreOffice / OpenOffice pipelines and cross-format document workflows

Rich Text Format (RTF)
~~~~~~~~~~~~~~~~~~~~~~

*Parser & Renderer:* ``RtfToAstConverter`` / ``RtfRenderer``

- Converts legacy RTF documents with paragraph, list, and inline formatting
- Renderer provides round-trip support for MailMerge-style workflows

HTML & Web Archives
~~~~~~~~~~~~~~~~~~~~

*Parsers:* ``HtmlToAstConverter`` & ``MhtmlToAstConverter`` — *Renderer:* ``HtmlRenderer``

- Sanitisation-aware HTML conversion with configurable handling of inline tags and raw HTML blocks
- Optional readability extraction (``--html-extract-readable``) removes navigation chrome using readability-lxml
- Secure remote fetching through ``NetworkFetchOptions`` (rate limiting, host allowlists, HTTPS enforcement)
- Template modes (inject/replace/jinja) in the renderer support custom HTML generation
- Native Hugo, Jekyll, MkDocs, Zola, and Eleventy site generation via ``generate-site`` command (:doc:`static_sites`)

Email Messages (EML)
~~~~~~~~~~~~~~~~~~~~

*Parser:* ``EmlToAstConverter`` (Outlook ``.msg`` files are handled by ``OutlookParser``)

- Reads a reply chain as a thread: oldest message first, each under a heading with its
  sender and date, from the HTML body when there is one. See :doc:`guides/email-threads`
- Keeps headers and lists attachments; ``--eml-collapse-boilerplate`` shows a repeated
  notice once

EPUB eBooks
~~~~~~~~~~~

*Parser:* ``EpubToAstConverter`` — *Renderer:* ``EpubRenderer``

- Chapter-aware extraction with configurable TOC generation and chapter merging
- Automatically resolves embedded resources and applies attachment policy

FictionBook 2.0 (FB2)
~~~~~~~~~~~~~~~~~~~~~

*Parser:* ``Fb2ToAstConverter``

- Supports standalone ``.fb2`` files and zipped ``.fb2`` bundles, validating archives before parsing
- Preserves FictionBook metadata (titles, authors, annotations, genres) and merges note bodies when desired
- Converts sections, poems, and epigraphs into structured headings and paragraphs while reusing HTML inline semantics
- Attachment pipeline handles embedded binaries (images) with the full ``attachment_mode`` feature set
- Options: ``Fb2Options`` (note inclusion, notes heading label, encoding fallbacks)

Compiled HTML Help (CHM)
~~~~~~~~~~~~~~~~~~~~~~~~

*Parser:* ``ChmParser``

- Opens Microsoft CHM archives, extracts HTML topics, and reuses the HTML converter for consistent output
- Useful when migrating legacy documentation sets

Markup & Knowledge-Management Formats
-------------------------------------

Markdown
~~~~~~~~

*Parser & Renderer:* ``MarkdownToAstConverter`` / ``MarkdownRenderer``

- Supports flavour-specific parsing and rendering (GFM, CommonMark, Markdown Plus, etc.)
- Enables bidirectional conversion to DOCX/HTML/PDF (see :doc:`python_api`)
- Works with ``MarkdownParserOptions`` and ``MarkdownRendererOptions`` for fine control of tables, code fences, and math

AsciiDoc
~~~~~~~~~

*Parser & Renderer:* ``AsciiDocParser`` / ``AsciiDocRenderer``

- Handles attributes, admonitions, include directives (secure by default), and inline formatting
- Renderer produces lightweight AsciiDoc, enabling round trips between Markdown and AsciiDoc ecosystems

reStructuredText
~~~~~~~~~~~~~~~~

*Parser & Renderer:* ``RestructuredTextParser`` / ``RestructuredTextRenderer``

- Parses documents using docutils, including directives, definition lists, and field lists
- Renderer targets Sphinx-friendly output and supports flavour-specific sanitisation

Textile
~~~~~~~

*Parser & Renderer:* ``TextileParser`` / ``TextileRenderer``

- Uses the ``textile`` library to turn Textile markup into HTML before reusing the HTML parser for AST construction
- Supports inline formatting, tables, and footnotes while honouring the shared attachment and security pipeline
- Rendering offers extended block syntax, HTML passthrough controls, and line-wrapping preferences
- Options: ``TextileParserOptions`` / ``TextileRendererOptions``

Man pages
~~~~~~~~~

*Parser & Renderer:* ``ManParser`` / ``ManRenderer``

- Reads Unix manual pages written with the man(7) macros (``.TH``, ``.SH``, ``.TP``, ``.IP``, ...) directly, without a roff installation
- Detected by extension (``.1`` to ``.9``, ``.man``) and confirmed by content: the first macro after comments and any preamble must be ``.TH``, so a rotated log such as ``app.log.1`` still reads as plain text
- Tagged paragraphs become definition lists, ``.IP`` bullets and numbers become lists, ``.RS``/``.RE`` nests them, ``.nf``/``.EX`` regions become code blocks, ``.UR``/``.MT`` become links and simple ``tbl`` tables become tables
- ``.TH`` fills the title, date and section metadata; the NAME line's description becomes the subject
- Reads the preamble pod2man writes (conditionals, string and macro definitions); other roff programming is ignored, and ``.so`` includes are reported but not followed
- mdoc(7) pages (``.Dd``/``.Sh``, as BSD systems use) are not read yet
- Renders any document as a man(7) page that groff and mandoc display: a leading ``# LS(1)`` heading (or the title metadata) fills ``.TH``, the next heading levels become ``.SH`` and ``.SS``, lists become ``.IP``, definition lists ``.TP``, code ``.EX``/``.EE``, links ``.UR``/``.UE`` and tables ``tbl``
- Rendering is lossy where man(7) has no counterpart: deeper headings become bold paragraphs, images their alt text, footnotes ``.TP`` items, and raw HTML is dropped; text is escaped (``\e``, ``\-`` for options, ``\[uXXXX]`` outside ASCII) so the page needs no preconv
- Options: ``ManParserOptions`` (``title_heading``, ``normalize_heading_case``) / ``ManRendererOptions`` (``section``, ``date``, ``source``, ``manual``, ``uppercase_section_headings``)

Org Mode
~~~~~~~~

*Parser & Renderer:* ``OrgParser`` / ``OrgRenderer``

- Provides full bidirectional conversions for headings, TODO keywords, drawer metadata, and code blocks
- Ideal for Emacs-based knowledge bases that need Markdown or DOCX exports

MediaWiki
~~~~~~~~~

*Parser:* ``MediaWikiParser`` — *Renderer:* ``MediaWikiRenderer``

- Full bidirectional conversion support for MediaWiki markup
- Parser handles wiki tables, templates, categories, internal/external links, and formatting
- Renderer emits MediaWiki markup from the common AST, enabling Markdown → Wiki migrations
- Combine with any parser to publish to wikis without manual rewriting
- Ideal for migrating between wiki platforms or converting wiki content to other formats

LaTeX / TeX
~~~~~~~~~~~

*Parser & Renderer:* ``LatexParser`` / ``LatexRenderer``

- Parses structural LaTeX (sections, environments, equations) into the AST
- Renderer can generate snippets suitable for inclusion in larger LaTeX projects

OpenAPI/Swagger Specifications
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

*Parser:* ``OpenApiParser``

- Supports both OpenAPI 3.x and Swagger 2.0 formats in YAML or JSON
- Parses API metadata (title, version, servers, contact, license)
- Converts paths and operations into structured headings with parameter and response tables
- Optional tag-based grouping for organized API documentation
- Includes component schema definitions with property tables
- Handles deprecated operations with filtering options

Essentials:

- Options class: ``OpenApiParserOptions`` (see :doc:`options`)
- CLI prefix: ``--openapi-*``

.. code-block:: bash

   # Convert OpenAPI spec to Markdown documentation
   all2md api-spec.yaml

   # Exclude deprecated endpoints
   all2md api-spec.yaml --openapi-no-include-deprecated

   # Disable tag grouping for sequential listing
   all2md swagger.json --openapi-no-group-by-tag

Data, Code, and Archives
------------------------

Spreadsheets (XLSX & ODS)
~~~~~~~~~~~~~~~~~~~~~~~~~~

*Parsers:* ``XlsxToAstConverter`` & ``OdsSpreadsheetToAstConverter``

- Iterate over worksheets with sheet filtering, row/column limits, and truncation indicators
- Produce clean Markdown tables with optional sheet-title headings

Delimited Files (CSV/TSV)
~~~~~~~~~~~~~~~~~~~~~~~~~~

*Parser & Renderer:* ``CsvToAstConverter`` / ``CsvRenderer``

- Dialect detection, encoding handling, and size guards for large datasets
- Shares spreadsheet options such as ``max_rows`` and ``max_cols``
- Renderer emits CSV from tabular AST content, enabling table extraction round-trips

Jupyter Notebooks (IPYNB)
~~~~~~~~~~~~~~~~~~~~~~~~~~

*Parser & Renderer:* ``IpynbToAstConverter`` / ``IpynbRenderer``

- Extracts code cells, rich outputs, and metadata with truncation controls for verbose outputs
- Renderer can rebuild lightweight notebooks from Markdown content

Archive Formats (TAR/7Z/RAR)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

*Parser:* ``ArchiveToAstConverter``

- Supports TAR (including .tgz, .tar.gz, .tbz2, .tar.bz2, .txz, .tar.xz), 7Z, and RAR archives
- A single compressed file that is not a tar (``ls.1.gz``, ``data.csv.gz``, ``page.html.bz2``, ``x.json.xz``) is decompressed, within the archive size limits, and converted as the file it holds
- Recursively extracts and converts parseable files to AST using appropriate format parsers
- Automatically detects and processes nested archives
- Supports file filtering with include/exclude patterns for selective extraction
- Extracts resource files (images, binaries) to attachment directory when configured
- Creates structured document with headings for each archive member
- Handles compressed archives transparently with automatic decompression

Data & Configuration Formats (JSON/YAML/TOML/INI)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

*Parsers & Renderers:* ``JsonParser``/``JsonRenderer``, ``YamlParser``/``YamlRenderer``,
``TomlParser``/``TomlRenderer``, ``IniParser``/``IniRenderer``

- Bidirectional conversion between structured data files and the common AST
- JSON and INI are built-in; YAML uses ``pyyaml`` and TOML uses ``tomli-w`` for writing
- By default these formats are rendered as a fenced code block, preserving the native
  syntax (and, for YAML/TOML/INI, comments) for syntax-highlighted viewing. Set
  ``literal_block=False`` (CLI: ``--<fmt>-no-literal-block``) to instead convert the
  data into a structured document with headings, tables for arrays of objects, and lists

Other Built-in Formats
~~~~~~~~~~~~~~~~~~~~~~~

Several additional parsers ship in the box and appear in the Format Matrix above:

- **BBCode** (``BBCodeParser``) — forum BBCode markup (input only)
- **DokuWiki** (``DokuWikiParser`` / ``DokuWikiRenderer``) — bidirectional DokuWiki markup
- **Evernote ENEX** (``EnexToAstConverter``) — Evernote export notes (input only)
- **Safari WebArchive** (``WebArchiveToAstConverter``) — ``.webarchive`` bundles (input only)
- **MBOX / Outlook** (``MboxToAstConverter`` / ``OutlookToAstConverter``) — mailbox and
  MSG/PST/OST email stores (input only)

Source Code & Plain Text
~~~~~~~~~~~~~~~~~~~~~~~~~

*Parsers:* ``SourceCodeToAstConverter`` & ``PlainTextToAstConverter`` — *Renderer:* ``PlainTextRenderer``

- ``sourcecode`` recognises over 100 source-code and config file extensions (69 distinct languages) via a built-in extension-to-language map, wrapping the content in a fenced code block tagged with the detected language
- ``plaintext`` handles everything else, mapping headings and simple structure where possible

ZIP Archives
~~~~~~~~~~~~

*Parser:* ``ZipToAstConverter``

- Recursively inspects archive members, auto-detects each entry's format, and merges content under section headings
- Supports include/exclude patterns, directory depth limits, and asset extraction for non-convertible files

AST JSON (Developer Format)
~~~~~~~~~~~~~~~~~~~~~~~~~~~

*Parser & Renderer:* ``AstJsonParser`` / ``AstJsonRenderer``

- Serialises the document AST to a stable JSON structure for testing, caching, or external tooling
- Helpful when building custom transforms or diffing structural changes

Next Steps
----------

- :doc:`cli` — complete reference for flags such as ``--format``, ``--preset``, ``--merge-from-list``, and rich output options
- :doc:`options` — exhaustive dataclass reference including security helpers and Markdown flavours
- :doc:`transforms` — manipulate content with built-in transforms (TOC generation, heading IDs, boilerplate removal)
- :doc:`attachments` — deep dive on download/base64/annotation strategies shared by every parser
