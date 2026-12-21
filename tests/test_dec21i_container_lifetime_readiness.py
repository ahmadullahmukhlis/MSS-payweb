from pyweb.container import Container
from pyweb.container_binding_lifetime_inventory import binding_counts, binding_keys_for, binding_missing, require_bindings, binding_readiness, resolve_required_bindings, binding_uninitialized, warm_singletons, binding_inventory_diff, binding_lifetime_gate

def test_binding_counts():
    c=Container();c.instance('db',7)
    assert binding_counts(c)=={'instance':1}


def test_binding_keys_for():
    c=Container();c.instance('db',7)
    assert binding_keys_for(c,'instance')==('db',)


def test_binding_missing():
    c=Container();c.instance('db',7)
    assert binding_missing(c,['db','x'])==('x',)


def test_require_bindings():
    c=Container();c.instance('db',7)
    assert require_bindings(c,['db'])==('db',)


def test_binding_readiness():
    c=Container();c.instance('db',7)
    assert binding_readiness(c,['db'])['db']['initialized']


def test_resolve_required_bindings():
    c=Container();c.instance('db',7)
    assert resolve_required_bindings(c,['db'])=={'db':7}


def test_binding_uninitialized():
    c=Container();c.instance('db',7)
    assert binding_uninitialized(c)==()


def test_warm_singletons():
    c=Container();c.instance('db',7)
    assert warm_singletons(c)=={}


def test_binding_inventory_diff():
    c=Container();c.instance('db',7)
    assert binding_inventory_diff(Container(),c)['added']==('db',)


def test_binding_lifetime_gate():
    c=Container();c.instance('db',7)
    assert binding_lifetime_gate(c,{'db':'instance'})['db']['lifetime']=='instance'
