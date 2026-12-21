# Add validation fixed decimal arithmetic

Module: `pyweb.validation_decimal_precision`.

- `add_fixed(left,right,*,precision,scale)`
- `subtract_fixed(left,right,*,precision,scale)`
- `multiply_fixed(value,multiplier,*,precision,scale)`
- `divide_fixed_exact(value,divisor,*,precision,scale)`
- `allocate_fixed(value,parts,*,precision,scale)`
- `fixed_range(value,minimum,maximum,*,precision,scale)`
- `require_fixed_range(value,minimum,maximum,*,precision,scale)`
- `fixed_fields(values,schema)`
- `fixed_rule(*,precision,scale)`
- `fixed_minor_total(values,*,precision,scale)`

Regression tests provide usage examples. CI execution pending.
