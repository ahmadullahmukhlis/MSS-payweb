
from pyweb.config_layer_provenance import source_policy, source_violations, require_trusted_sources, layer_required_sources, require_source_contract, layer_override_report, layer_key_origins, layer_source_counts, source_history_violations, resolve_strict_sources

def test_source_policy():
    layers=[('base',{'a':1}),('env',{'a':2})]
    assert source_policy({'a':['base']})=={'a':frozenset({'base'})}


def test_source_violations():
    layers=[('base',{'a':1}),('env',{'a':2})]
    assert source_violations(layers,{'a':['base']})==('a',)


def test_require_trusted_sources():
    layers=[('base',{'a':1}),('env',{'a':2})]
    assert require_trusted_sources(layers,{'a':['env']})[0]['a']==2


def test_layer_required_sources():
    layers=[('base',{'a':1}),('env',{'a':2})]
    assert layer_required_sources(layers,{'missing':['base']})==('missing',)


def test_require_source_contract():
    layers=[('base',{'a':1}),('env',{'a':2})]
    assert require_source_contract(layers,{'a':['env']})[1]['a']=='env'


def test_layer_override_report():
    layers=[('base',{'a':1}),('env',{'a':2})]
    assert layer_override_report(layers)=={'a':('base','env')}


def test_layer_key_origins():
    layers=[('base',{'a':1}),('env',{'a':2})]
    assert layer_key_origins(layers,['a','missing'])=={'a':'env','missing':None}


def test_layer_source_counts():
    layers=[('base',{'a':1}),('env',{'a':2})]
    assert layer_source_counts(layers)=={'env':1}


def test_source_history_violations():
    layers=[('base',{'a':1}),('env',{'a':2})]
    assert source_history_violations(layers,{'a':['env']})==('a',)


def test_resolve_strict_sources():
    layers=[('base',{'a':1}),('env',{'a':2})]
    assert resolve_strict_sources(layers,{'a':['base','env']})[0]=={'a':2}
