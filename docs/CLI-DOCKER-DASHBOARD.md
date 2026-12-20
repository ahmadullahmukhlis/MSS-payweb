# Docker status dashboard

Use `pyweb docker:status --table` for a readable list of service, container, state and health, or `pyweb docker:status --json` for structured records. Both query Compose ps --all, including stopped containers. The default docker:status command retains native Compose output. Supports JSON arrays and newline-delimited JSON. Requires Docker Compose v2 with JSON ps support. Does not expose container command or environment values; preserves subprocess failures. Tests mock Docker; live Docker verification remains required.
