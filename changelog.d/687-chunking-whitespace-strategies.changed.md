- **Chunking strategies `semantic`, `token`, and `char` now work without `tiktoken`.**
  `WhitespaceCounter` now exposes word-boundary `token_spans()`, allowing `TokenChunker`,
  `CharChunker`, and `chunk_ast` to run with `--token-counter whitespace` or fall back
  automatically under `--token-counter auto` when `tiktoken` is not installed. `tiktoken`
  remains the default whenever installed ([#687](https://github.com/thomas-villani/all2md/issues/687)).
