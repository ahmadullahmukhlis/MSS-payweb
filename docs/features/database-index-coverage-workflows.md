# Add database index coverage workflows

Module: `pyweb.database_index_prefix_coverage`.

- `index_prefixes(columns)`
- `index_prefix_map(rows)`
- `index_prefix_matches(rows,columns)`
- `index_prefix_missing(rows,requirements)`
- `index_prefix_redundancy_candidates(rows)`
- `index_coverage_ratio(report)`
- `require_index_coverage(db,table,requirements,*,schema=None)`
- `index_coverage_batch(db,requirements,*,schema=None)`
- `index_coverage_gate(db,requirements,*,schema=None)`
- `index_coverage_changes(before,after)`

Regression tests provide usage examples. CI execution pending.
