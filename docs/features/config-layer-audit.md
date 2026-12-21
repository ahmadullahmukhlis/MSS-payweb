# Add config layer audit

Python-native API in `pyweb.config_layer_provenance`.

- `require_layer_keys(layers,keys)`: example assertion `require_layer_keys([('base',{'a':1})],['a'])=={'a':1}`.
- `source_keys(layers,name)`: example assertion `source_keys([('base',{'a':1}),('env',{'a':2})],'env')==('a',)`.
- `overridden_keys(layers)`: example assertion `overridden_keys([('a',{'x':1}),('b',{'x':2})])==('x',)`.
- `layer_conflicts(layers,protected)`: example assertion `layer_conflicts([('a',{'x':1}),('b',{'x':2})],['x'])==('x',)`.
- `resolve_protected(layers,protected)`: example assertion `resolve_protected([('a',{'x':1})],['x'])[0]=={'x':1}`.
- `layer_source_changes(before,after)`: example assertion `layer_source_changes([('a',{'x':1})],[('b',{'x':1})])['changed']==('x',)`.
- `layer_value_changes(before,after)`: example assertion `layer_value_changes([('a',{'x':1})],[('a',{'x':2})])['changed']==('x',)`.
- `select_layer(layers,name)`: example assertion `select_layer([('base',{'x':1})],'base')=={'x':1}`.
- `resolve_allowed(layers,allowed)`: example assertion `resolve_allowed([('a',{'x':1})],['x'])[1]=={'x':'a'}`.
- `provenance_report(layers)`: example assertion `provenance_report([('a',{'secret':'hidden'})])=={'keys':('secret',),'sources':{'secret':'a'},'overridden':(),'layers':('a',)}`.

Tests are included; CI execution is required before release.
