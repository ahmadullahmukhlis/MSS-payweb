# Generator output

All built-in `make:*` commands display created paths and a final file count. Add `--json` to receive a structured `created` array and `count` for automation. Existing generator flags, file-writing safeguards and error handling are unchanged. Success is printed only after generation returns. Human-readable output strips terminal control characters. Existing scripts parsing the old text output should switch to JSON.
