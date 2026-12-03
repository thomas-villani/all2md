- **A file named on the command line is converted whatever its extension.**
  `all2md data.csv.gz`, `rcat notes.md.xz` and `all2md notes --format markdown` said "No
  valid input files found", because a named file had to carry one of the registered
  extensions, the same filter that picks files out of a folder. `.gz`, `.bz2` and `.xz`
  files, and files with no extension, already converted through the Python API and
  stdin. The filter now applies only to what a folder or a glob expands to.
