- **SECURITY.md and the troubleshooting guide corrected.**
  - SECURITY.md:
    - Vulnerabilities are reported privately through GitHub's "Report a vulnerability", with
      email as the fallback.
    - The allowlist example now uses `validate_local_path` with `allow_cwd_files=False`. The
      old example used `validate_local_file_access`, which passes any path that isn't a
      `file://` URL.
    - The archive example uses `ZipOptions`.
    - The claim about checking permissions and symlinks is replaced by what all2md does:
      it resolves paths before checking an allowlist.
  - Troubleshooting:
    - `--safe-mode` is no longer listed as a preset for untrusted HTML, because it turns
      on remote fetching.
    - The page-chunking loop counts pages from 1.
    - The format name is `plaintext`, not `txt`, and the repository URL is fixed.
    - Scanned PDFs point to OCR and `all2md report`, and the image section explains the
      images-dropped notice.
    - The email section describes the 1.20 thread model.
- GitHub Discussions links, which went nowhere, now point to Issues or the troubleshooting
  guide.
