# Add config enum runtime policy

Module: `pyweb.config_enum_values`.

- `enum_is_valid(enum_type,value,**options)`
- `enum_serialize(member,*,by='value')`
- `enum_rule(enum_type,**options)`
- `enum_choice_csv(enum_type,raw,*,maximum=100,**options)`
- `enum_config_defaults(values,schema,defaults)`
- `enum_config_document(values,*,by='value')`
- `enum_config_changes(previous,current)`
- `enum_allowed_rule(enum_type,allowed,**options)`
- `enum_value_map(enum_type)`
- `enum_transition(current,target,transitions)`

Regression tests provide usage examples. CI execution pending.
