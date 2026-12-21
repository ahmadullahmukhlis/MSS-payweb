# Add inertia shared provider contract

API module: `pyweb.inertia_shared_prop_pipeline`.

- `validated_provider(provider,validators,*,required=())`: `validated_provider(lambda r:{'a':1},{'a':lambda v:type(v) is int},required=['a'])(None)=={'a':1}`.
- `default_provider(values)`: `default_provider({'a':1})(None)=={'a':1}`.
- `transform_provider(provider,transforms)`: `transform_provider(lambda r:{'a':1},{'a':str})(None)=={'a':'1'}`.
- `exclude_provider(provider,names)`: `exclude_provider(lambda r:{'a':1,'b':2},['b'])(None)=={'a':1}`.
- `rename_provider(provider,aliases)`: `rename_provider(lambda r:{'a':1},{'a':'b'})(None)=={'b':1}`.
- `authorized_provider(provider,authorize)`: `authorized_provider(lambda r:{'secret':1},lambda r:False)(None)=={}`.
- `bounded_json_provider(provider,*,max_bytes=65536)`: `bounded_json_provider(lambda r:{'a':1})(None)=={'a':1}`.
- `fallback_provider(provider,defaults)`: `fallback_provider(lambda r:{'a':2},{'a':1,'b':3})(None)=={'a':2,'b':3}`.
- `provider_contract_report(provider,request,*,allowed,required=())`: `provider_contract_report(lambda r:{'a':1},None,allowed=['b'],required=['b'])=={'missing':('b',),'unexpected':('a',)}`.
- `merge_page_props(pipeline,request,props)`: `merge_page_props(SharedProps([lambda r:{'a':1}]),None,{'b':2})=={'a':1,'b':2}`.

CI execution required before release.
