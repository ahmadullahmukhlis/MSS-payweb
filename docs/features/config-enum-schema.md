# Add config enum schema

API module: `pyweb.config_enum_values`.

- `enum_members(enum_type,*,aliases=False)`: `tuple(enum_members(E))==('A','B')`.
- `enum_choices(enum_type)`: `enum_choices(E)==('a','b')`.
- `enum_names(enum_type,*,aliases=False)`: `enum_names(E)==('A','B')`.
- `parse_enum(enum_type,value,*,by='value',case_sensitive=True)`: `parse_enum(E,'A',by='name') is E.A`.
- `enum_batch(enum_type,values,*,by='value',case_sensitive=True,distinct=False)`: `enum_batch(E,['a','b'])==(E.A,E.B)`.
- `enum_or_default(enum_type,value,default,**options)`: `enum_or_default(E,None,'a') is E.A`.
- `enum_fields(values,schema)`: `enum_fields({'mode':'a'},{'mode':E})=={'mode':E.A}`.
- `enum_require(enum_type,value,allowed,**options)`: `enum_require(E,'a',['a']) is E.A`.
- `enum_alias_map(enum_type,aliases,value)`: `enum_alias_map(E,{'legacy':'A'},'legacy') is E.A`.
- `enum_document(enum_type)`: `enum_document(E)[0]=={'name':'A','value':'a','aliases':()}`.

CI execution required before release.
