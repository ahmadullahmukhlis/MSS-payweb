# Add orm mass assignment workflows

Module: `pyweb.orm_mass_assignment_policy`.

- `assignment_fields(policy)`
- `assignment_rejected(policy,values)`
- `assignment_require(policy,values,required=())`
- `assignment_defaults(policy,values,defaults)`
- `assignment_restrict(policy,fields)`
- `assignment_intersect(left,right)`
- `assignment_batch(policy,records,*,maximum=1000)`
- `assignment_changes(policy,before,after)`
- `assignment_transform(policy,values,transforms)`
- `assign_model(policy,model,values)`

Regression tests provide usage examples. CI execution pending.
