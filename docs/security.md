# Security hygiene

Install `pre-commit` and run `pre-commit install` to scan staged files. CI runs the pinned detect-secrets hook on all tracked files. Review any finding privately; do not paste secret values into issues, logs, or advisor briefs. Revoke exposed credentials and coordinate history remediation before publishing.

The hook checks the current tree, not history. Before publication, scan every reachable historical blob with detect-secrets 1.5.0 and separately check commit messages and blobs for email addresses and personal paths. Keep scan output private and report only sanitized findings. Local `.env` files, `.advisor/`, and evaluation logs must remain untracked. The advisor rejects `.env` variants and `.advisor` paths supplied as files or error files and refuses a diff containing them.

The baseline records two reviewed false positives: the policy sentence in `.codex/agents/security.toml` and the scanner dependency version in `.github/workflows/security.yml`. It suppresses only those matching findings, not those files or detector classes. Recheck both findings whenever their surrounding text changes, and review any new baseline entry before accepting it.
