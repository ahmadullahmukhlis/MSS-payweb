# Add cli environment release gate

API module: `pyweb.cli_environment_check`.

- `issue_summary(issues)`
- `issue_codes(issues,*,level=None)`
- `environment_status(root='.',*,environ=None)`
- `require_environment(root='.',*,environ=None,strict=False)`
- `missing_settings(issues)`
- `environment_exit_code(issues,*,strict=False)`
- `environment_public_report(issues)`
- `environment_issue_changes(previous,current)`
- `environment_required_presence(environ,names)`
- `environment_json_summary(root='.',*,environ=None)`

See regression tests for usage. CI execution pending.
