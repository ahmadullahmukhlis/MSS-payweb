# Add cli alias lifecycle contract

API module: `pyweb.cli_explicit_command_aliases`.

- `validate_aliases(group,aliases)`
- `alias_plan(group,aliases)`
- `alias_targets(group)`
- `require_alias(group,alias,target)`
- `remove_alias(group,alias,target)`
- `alias_scope(group,aliases)`
- `aliases_for(group,target)`
- `alias_registry_report(group,aliases)`
- `alias_changes(previous,current)`
- `install_aliases_checked(group,aliases)`

See regression tests for usage. CI execution pending.
