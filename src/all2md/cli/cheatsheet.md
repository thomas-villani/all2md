# all2md CLI Cheatsheet

Quick reference for the most common `all2md` commands. Run `all2md help` for the
tiered help, `all2md help full` for every option, or `all2md <command> --help` for a
specific subcommand.

## Convert

```bash
all2md document.pdf                      # convert to Markdown on stdout
all2md report.docx --out report.md       # write to a file
all2md page.html --output-format rst     # choose the output format
all2md slides.pptx | wc -w               # pipe Markdown into other tools

# Many files / directories
all2md ./docs --output-dir ./out        # convert a directory into ./out
all2md ./docs --output-dir ./out -r      # recurse into subdirectories
all2md ./docs --output-dir ./out -p 8    # parallel, 8 workers
all2md ./docs --output-dir ./out -r --preserve-structure   # mirror the input tree
                                         # (-o/--out names one output file; many need --output-dir)

# Attachments / images
all2md report.pdf --attachment-mode save --attachment-output-dir ./images
all2md report.pdf --attachment-mode skip      # drop images entirely
all2md report.pdf --attachment-mode base64    # embed images in the Markdown
```

## Read in the terminal

```bash
all2md document.pdf --rich               # draw the document in the terminal (fancy cat)
rcat document.pdf                        # alias for `all2md ... --rich`
all2md read document.pdf                 # interactive viewer: outline, links (rcat -i; [tui] extra)
all2md read docs/                        # ...on a tree of a folder's documents (t returns to it)
all2md document.pdf --pager              # page long output
rcat paper.pdf --math unicode            # show math as Unicode symbols, not LaTeX
rcat notes.md --clickable-links web      # make http(s) links clickable (none/web/all)
```

## Preview & edit

```bash
all2md view report.pdf                   # open an HTML preview in the browser
all2md view report.pdf --dark            # dark theme
all2md view ./docs -r                    # browse a folder: every document, each opened on click
all2md view ./docs --port 8080           # the folder server on a fixed port
all2md edit notes.md                     # browser-based Markdown/WYSIWYG editor, saves back
```

## Extract & navigate

```bash
all2md book.pdf --outline                # print the heading outline
all2md book.pdf --extract "Introduction" # extract a section by heading
all2md book.pdf --extract "#:1-3"        # extract sections 1-3 (1-based)
all2md book.pdf --extract table:2        # extract the 2nd table
all2md book.pdf --head 20                # first 20 rendered lines
all2md book.pdf --lines 40:80            # a line range
all2md book.pdf --slice 2/5              # the 2nd of 5 balanced slices
all2md book.pdf --split-by h1 --output-dir parts/   # split into files at H1 boundaries
```

## Search

```bash
all2md grep "revenue" report.pdf         # grep through any document format
all2md grep -i "todo" ./specs/*.docx     # case-insensitive across many files
all2md grep -l "draft" ./specs/          # only the names of matching files
                                         # (-c counts, -v inverts, -w matches whole words)
all2md grep -q "secret" doc.pdf && echo found   # exit 0 on a match, 1 on none, 2 on error
all2md search "machine learning" ./papers/        # ranked keyword search
all2md search "project timeline" --vector ./docs/     # vector / semantic search ([search] extra)
```

## Chunk for RAG / LLMs

```bash
all2md chunk report.pdf --strategy semantic --max-tokens 512 --overlap 64   # JSONL
all2md chunk report.pdf --strategy section --out chunks.jsonl
all2md chunk report.pdf --avoid-table-split --avoid-code-split   # keep tables/code whole
all2md chunk report.pdf --drop-elements image,table              # strip noise
all2md chunk report.pdf --format pretty                          # human-readable
```

Each chunk is JSONL with section + page provenance. `pip install "all2md[chunk]"` enables
real token counting (`--strategy semantic/token/char`).

## Compare, lint & minify

```bash
all2md diff old.pdf new.pdf              # unified diff of two documents (any format)
all2md diff old.docx new.docx --format html --output diff.html
all2md lint report.docx                  # lint structure/headings/links/tables/typography
all2md lint report.docx --profile prose  # a curated rule bundle
all2md llm-minify report.pdf             # strip tokens for cheaper LLM input
```

## Generate

```bash
all2md notes.md --out notes.docx                        # Markdown -> DOCX (the .docx picks the format)
all2md notes.md --out notes.docx --template-docx house.docx   # use your Word styles
all2md notes.md --out notes.docx --docx-renderer-local-files-allow-local-files
                                                        # ...and embed its local images (off since 1.19)
all2md contract.pdf --out contract.docx                 # PDF -> Word: page setup, footnotes, headers
all2md generate-site ./docs --output-dir site --generator mkdocs   # build a static site
all2md arxiv paper.md -o submission.tar.gz              # ArXiv-ready LaTeX package
```

## Transform during conversion

```bash
all2md report.docx --transform remove-images
all2md report.docx --transform heading-offset --heading-offset 1
all2md list-transforms                   # list available transforms
```

## Stdin / pipes (use '-' for stdin)

```bash
cat report.html | all2md - --format html --rich
curl https://example.com/doc.pdf | all2md - | grep "important"
echo "<h1>Note</h1>" | all2md view -
cat doc.pdf | all2md grep "term" -
echo "<p>v1</p>" | all2md diff - v2.html

# Paths, not content: --files-from reads a list of files ('-' = stdin)
fzf | all2md read --files-from -              # pick a document, read it
fzf -m --print0 | all2md grep "term" --files-from - --null
```

## Utilities

```bash
all2md list-formats                      # list supported input/output formats
all2md check-deps                        # check optional dependencies
all2md config generate --out .all2md.toml   # scaffold a config file
all2md completion bash                   # shell completion script (bash/zsh/powershell)
all2md install-skills                    # install bundled agent skills
all2md mcp                               # run the MCP server over stdio ([mcp] extra)
all2md llm-help [topic]                  # print the CLI guide for LLMs/agents
all2md help cheatsheet                   # print this cheatsheet
```
