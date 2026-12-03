- **The cheatsheet's commands run as written** (`all2md help cheatsheet` and the docs page).
  The batch lines used `-o`, which names one output file, so they printed everything to
  the screen; they now use `--output-dir`, as does `--split-by`. `search --semantic` is
  `--vector`, and `generate-site` and `arxiv` have their required `--output-dir` and
  `-o`. New lines cover `--template-docx`, embedding local images in Word output, PDF to
  Word, grep's `-l`/`-q` and exit codes, `--math unicode`, `--clickable-links`,
  `--attachment-mode base64` and `all2md mcp`.
