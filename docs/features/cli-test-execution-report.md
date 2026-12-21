# Add cli test execution report

API module: `pyweb.cli_test_summary`.

- `test_outcome(code)`
- `test_exit_report(code,duration_ms)`
- `pytest_arguments(arguments)`
- `pytest_command(arguments=())`
- `run_test_report(arguments=(),*,runner=None,clock=perf_counter)`
- `require_test_success(report)`
- `test_report_json(report)`
- `test_suite_report(reports)`
- `run_test_suites(suites,*,runner=None,clock=perf_counter,fail_fast=False)`
- `test_exit_status(reports)`

See regression tests for usage. CI execution pending.
