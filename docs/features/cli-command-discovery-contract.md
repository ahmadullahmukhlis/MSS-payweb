# Add cli command discovery contract

API module: `pyweb.cli_command_search`.

- `command_inventory(rows,*,maximum=1000)`
- `command_namespaces(rows)`
- `group_commands(rows)`
- `exact_command(rows,name)`
- `command_prefix(rows,prefix,*,limit=20)`
- `search_commands(rows,query,*,namespace=None,limit=20)`
- `command_search_report(rows,query,*,namespace=None,limit=20)`
- `command_catalog_changes(previous,current)`
- `command_catalog_json(rows)`
- `require_command_namespace(rows,namespace)`

See regression tests for usage. CI execution pending.
