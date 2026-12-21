# Add config snapshot release contract

Module: `pyweb.config_safe_snapshot`.

- `snapshot_decode(raw)`
- `snapshot_verified(path,expected_digest)`
- `snapshot_to_settings(data,*,database_url)`
- `snapshot_load_verified(path,expected_digest,*,database_url)`
- `snapshot_compare_write(path,expected_digest,current,*,lock)`
- `snapshot_public_diff(before,after)`
- `snapshot_release_gate(expected,actual)`
- `snapshot_inventory(documents)`
- `snapshot_fleet_gate(expected,documents)`
- `snapshot_check_file(path,expected)`

Regression tests provide usage examples. CI execution pending.
