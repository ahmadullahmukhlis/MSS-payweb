# Deployment readiness reports

Use `pyweb release:check --table` for a formatted local configuration report, or `pyweb release:check --json` for structured findings. Add `--strict` to treat warnings as blockers in CI. Errors always return exit code 1; default warning behavior and legacy text output are preserved. Existing checks are unchanged. A successful local check is not a security certification or production readiness guarantee. Independent review remains required.
