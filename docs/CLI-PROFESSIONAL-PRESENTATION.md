# Professional command console

Run `pyweb`, `pyweb list`, or `pyweb --help` to display commands grouped by namespace with descriptions. Use `pyweb help make:controller` for command-specific options. `pyweb --no-ansi list` forces plain text; `pyweb list --ansi` forces colors. Automatic colors respect TTY, NO_COLOR and TERM=dumb. Existing command parsing, JSON inventory, subprocess arguments and version output remain unchanged. No extra runtime dependency is required.

Regression tests: `python -m pytest tests/test_cli_professional_presentation.py -q`.
