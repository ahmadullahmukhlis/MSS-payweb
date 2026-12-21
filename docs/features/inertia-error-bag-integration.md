# Add inertia error bag integration

Python-native API in `pyweb.inertia_validation_error_bag_adapter`.

- `validation_messages(errors)`: example assertion `validation_messages({'email':['Required','Invalid']})=={'email':'Required'}`.
- `validation_bag(errors,*,name='default')`: example assertion `validation_bag({'a':['Required']})=={'default':{'a':'Required'}}`.
- `exception_bag(exc,*,name='default')`: example assertion `exception_bag(__import__('pyweb.validation',fromlist=['ValidationError']).ValidationError({'a':['Required']}))=={'default':{'a':'Required'}}`.
- `prefix_fields(errors,prefix)`: example assertion `prefix_fields({'a':'Invalid'},'form')=={'form.a':'Invalid'}`.
- `rename_fields(errors,aliases)`: example assertion `rename_fields({'a':'Invalid'},{'a':'b'})=={'b':'Invalid'}`.
- `replace_bag(bags,name,errors)`: example assertion `replace_bag({'a':{'x':'old'}},'a',{'x':'new'})=={'a':{'x':'new'}}`.
- `remove_bag(bags,name)`: example assertion `remove_bag({'a':{'x':'old'}},'a')=={}`.
- `translate_bag(errors,translator)`: example assertion `translate_bag({'a':'invalid'},str.upper)=={'a':'INVALID'}`.
- `error_props(bags,*,selected=None)`: example assertion `error_props({'a':{'x':'error'}},selected='a')=={'errors':{'x':'error'}}`.
- `bag_changes(before,after)`: example assertion `bag_changes({'a':{'x':'old'}},{'a':{'x':'new'}})['changed']==('a',)`.

Tests are included; CI execution is required before release.
