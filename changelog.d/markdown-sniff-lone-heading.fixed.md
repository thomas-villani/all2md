- **A one-line Markdown heading is read as Markdown.** `echo "# Notes" | all2md -` and
  `to_markdown("# Hello World")` gave `\# Notes`, because content-based detection asked
  for two kinds of Markdown mark. Text that is a single heading line and nothing else is
  now Markdown; shebangs, `#include`, hashtags and comment lines followed by code are
  still plain text.
