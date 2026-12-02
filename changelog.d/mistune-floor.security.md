- **all2md now requires mistune 3.3.4.** Older releases take quadratic time on crafted
  links (CVE-2026-97698, GHSA-phmp-hrw4-r36r) and crafted inline images (CVE-2026-97699,
  GHSA-ww7q-mxrj-5ffg). mistune is a core dependency that parses Markdown input, and the
  old floor, 3.3.2, let an environment keep an affected release; an upgrade of all2md now
  pulls it forward.
