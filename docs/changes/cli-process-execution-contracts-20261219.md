# Add allowlisted subprocess plans and bounded command execution

Ten implementation operations:
- `validate_argv`
- `validate_timeout`
- `resolve_executable`
- `resolve_workdir`
- `command_plan`
- `run_checked`
- `require_success`
- `run_required`
- `exit_report`
- `run_report`

Run `python -m pytest -q tests/test_cli_process_execution_contracts_20261219.py`. CI pending.

Only use operator-approved executables and arguments. Allowlisting an executable does not sandbox it or make arbitrary arguments safe; process timeouts do not guarantee descendant termination. Use a trusted stable filesystem.
