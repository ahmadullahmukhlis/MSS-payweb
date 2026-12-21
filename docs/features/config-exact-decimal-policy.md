# Add config exact decimal policy

API module: `pyweb.config_decimal_values`.

- `bounded_decimal(value,*,minimum=None,maximum=None,max_digits=100)`: `bounded_decimal('1.25')==Decimal('1.25')`.
- `decimal_fixed(value,scale,*,rounding=None)`: `decimal_fixed('1.2',2)==Decimal('1.20')`.
- `decimal_config_text(value,scale,**options)`: `decimal_config_text('1',2)=='1.00'`.
- `decimal_config_units(value,scale,**options)`: `decimal_config_units('1.25',2)==125`.
- `decimal_from_units(value,scale)`: `str(decimal_from_units(125,2))=='1.25'`.
- `decimal_percentage(value)`: `decimal_percentage('12.5')==Decimal('0.125')`.
- `decimal_ratio(value,denominator)`: `decimal_ratio('1','4')==Decimal('.25')`.
- `decimal_config_fields(values,schema)`: `decimal_config_fields({'rate':'0.2'},{'rate':{'minimum':0}})=={'rate':Decimal('0.2')}`.
- `decimal_config_sum(values,scale)`: `decimal_config_sum(['1.01','2.02'],2)==Decimal('3.03')`.
- `decimal_step(value,step,*,anchor=0)`: `decimal_step('0.3','0.1')`.

CI execution required before release.
