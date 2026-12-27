- **The CLI now opens files and folders with brackets in their names.** A path
  like `report[1].docx` could select `report1.docx` or fail when given as an
  absolute path. Existing paths take precedence, and wildcard patterns still
  work inside bracketed folders ([#792](https://github.com/thomas-villani/all2md/issues/792)).
