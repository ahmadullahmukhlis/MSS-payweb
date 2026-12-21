# Add validation field group rules

Module: `pyweb.validation_mutually_exclusive_fields`.

- `field_group(fields)`
- `populated_fields(data,fields)`
- `missing_group_fields(data,fields)`
- `field_group_cardinality(data,fields,*,minimum=0,maximum=None)`
- `all_or_none_fields(data,fields)`
- `exactly_one_field(data,fields)`
- `select_exclusive_field(data,fields,*,required=True)`
- `field_group_errors(data,groups)`
- `required_group_selection(data,trigger,groups)`
- `exclusive_group_rule(fields,*,required=False)`

Regression tests provide usage examples. CI execution pending.
