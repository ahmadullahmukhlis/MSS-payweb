from pyweb.config_layer_provenance import require_layer_keys, source_keys, overridden_keys, layer_conflicts, resolve_protected, layer_source_changes, layer_value_changes, select_layer, resolve_allowed, provenance_report

def test_require_layer_keys():
    assert require_layer_keys([('base',{'a':1})],['a'])=={'a':1}


def test_source_keys():
    assert source_keys([('base',{'a':1}),('env',{'a':2})],'env')==('a',)


def test_overridden_keys():
    assert overridden_keys([('a',{'x':1}),('b',{'x':2})])==('x',)


def test_layer_conflicts():
    assert layer_conflicts([('a',{'x':1}),('b',{'x':2})],['x'])==('x',)


def test_resolve_protected():
    assert resolve_protected([('a',{'x':1})],['x'])[0]=={'x':1}


def test_layer_source_changes():
    assert layer_source_changes([('a',{'x':1})],[('b',{'x':1})])['changed']==('x',)


def test_layer_value_changes():
    assert layer_value_changes([('a',{'x':1})],[('a',{'x':2})])['changed']==('x',)


def test_select_layer():
    assert select_layer([('base',{'x':1})],'base')=={'x':1}


def test_resolve_allowed():
    assert resolve_allowed([('a',{'x':1})],['x'])[1]=={'x':'a'}


def test_provenance_report():
    assert provenance_report([('a',{'secret':'hidden'})])=={'keys':('secret',),'sources':{'secret':'a'},'overridden':(),'layers':('a',)}
