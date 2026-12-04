- **Installation guide corrected.**
  - The uv recipes now install `"all2md[all]"`; a bare `uvx all2md document.pdf` has no
    PDF support.
  - Every extra is quoted, so the commands work in zsh.
  - It lists the extras that `[all]` leaves out, what the base install reads, and the
    real missing-package error.
  - The development setup is now `uv sync --extra all --extra dev`.
  - It describes the MCP server's `Dockerfile`.
