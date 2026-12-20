# Migration output

Run `pyweb migrate` or `pyweb migrate:rollback` for aligned operation summaries with total elapsed time in milliseconds. Add `--json` for structured successful results. The timing covers the entire migration operation rather than individual migration durations. Existing sanitized error reporting and exit codes are preserved; errors remain on stderr even in JSON mode. No success is printed if the operation raises.
