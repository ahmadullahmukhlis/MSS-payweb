# Add validation conditional schema rules

Module: `pyweb.validation_dependent_fields`.

- `conditions_match(data,conditions,*,mode='all')`
- `require_if_conditions(data,field,conditions,*,mode='all')`
- `prohibit_if_conditions(data,field,conditions,*,mode='all')`
- `required_by_value(data,trigger,requirements)`
- `exclude_when(data,fields,conditions)`
- `dependent_field_errors(data,dependencies)`
- `conditional_rule(conditions,rule,*,otherwise=True)`
- `field_relation(data,left,right,compare)`
- `dependent_fields_report(data,*,required,prohibited)`
- `validate_dependent_fields(data,**rules)`

Regression tests provide usage examples. CI execution pending.
