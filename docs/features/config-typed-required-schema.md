# Add config typed required schema

API module: `pyweb.config_required_keys`.

- `validate_schema(schema)`: `validate_schema({'port':int})=={'port':int}`.
- `typed_config(values,schema,*,reject_unknown=False)`: `typed_config({'port':'80'},{'port':int})=={'port':80}`.
- `config_with_defaults(values,defaults,schema)`: `config_with_defaults({}, {'port':'80'},{'port':int})=={'port':80}`.
- `config_missing(values,keys,*,reject_blank=True)`: `config_missing({'a':' '},['a','b'])==('a','b')`.
- `config_unknown(values,schema)`: `config_unknown({'a':1,'b':2},{'a':int})==('b',)`.
- `config_check(values,schema)`: `config_check({'a':'x'},{'a':int,'b':int})=={'a':'invalid','b':'missing'}`.
- `config_optional(values,schema)`: `config_optional({'a':'2'},{'a':int,'b':int})=={'a':2}`.
- `config_namespace(values,prefix)`: `config_namespace({'APP_PORT':'80','OTHER':'x'},'APP_')=={'PORT':'80'}`.
- `typed_namespace(values,prefix,schema)`: `typed_namespace({'APP_PORT':'80'},'APP_',{'PORT':int})=={'PORT':80}`.
- `config_schema_report(values,schema)`: `config_schema_report({'a':'1'},{'a':int})=={'valid':True,'errors':{},'unknown':()}`.

CI execution required before release.
