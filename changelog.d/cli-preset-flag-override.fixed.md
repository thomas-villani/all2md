- **A flag you type now overrides a security preset, as the CLI said it would.**
  `--safe-mode`, `--paranoid-mode` and `--strict-html-sanitize` were applied after every
  flag, so `--paranoid-mode --html-max-asset-size-bytes 10485760` still capped assets at
  5 MB, and `--html-network-allow-remote-fetch` could not relax one setting, in whichever
  order they were given, while the CLI printed that explicit flags win. A preset now
  sits above environment variables and the config file and below the command line's own
  flags; the rest of the preset still applies.
