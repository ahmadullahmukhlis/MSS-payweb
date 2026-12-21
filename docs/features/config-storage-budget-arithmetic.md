# Add config storage budget arithmetic

Module: `pyweb.config_byte_quantities`.

- `quantity_difference(left,right)`
- `quantity_multiply(value,count)`
- `quantity_split(value,*,block_size)`
- `quantity_percentage(value,basis_points)`
- `quantity_budget_report(maximum,used,requested=0)`
- `quantity_require_budget(maximum,used,requested=0)`
- `quantity_budget_fields(values,limits)`
- `quantity_transfer_seconds(value,bytes_per_second)`
- `quantity_allocation(maximum,requests)`
- `quantity_parse_config(values,defaults,*,maximums=None)`

Regression tests provide usage examples. CI execution pending.
