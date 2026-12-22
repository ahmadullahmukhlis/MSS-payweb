from pyweb import database_multi_connection_registry as m
from types import SimpleNamespace
import pytest
def registry():
    r=m.Connections.__new__(m.Connections);r.default='a'
    r.databases={k:SimpleNamespace(engine=SimpleNamespace(dialect=SimpleNamespace(name=v))) for k,v in [('a','sqlite'),('b','postgresql')]}
    return r

def test_connection_selection():
    assert m.connection_selection(registry(),['b'])==('b',)

def test_connection_require_dialect():
    assert m.connection_require_dialect(registry(),'b','postgresql').engine.dialect.name=='postgresql'

def test_connection_require_dialects():
    assert set(m.connection_require_dialects(registry(),{'a':'sqlite'}))=={'a'}

def test_connection_default_contract():
    assert m.connection_default_contract(registry(),name='a',dialect='sqlite').engine.dialect.name=='sqlite'

def test_connection_inventory_delta():
    assert m.connection_inventory_delta(registry(),registry().with_default('b'))['default_changed']

def test_connection_select_healthy():
    assert _healthy()==('a',)

def test_connection_require_quorum():
    assert _quorum()==('a',)

def test_connection_probe_isolated():
    assert m.connection_probe_isolated(registry(),lambda db:True)['a']['healthy']

def test_connection_transaction_gate():
    assert _transaction()==5

def test_connection_require_inventory():
    assert m.connection_require_inventory(registry(),{'a':'sqlite','b':'postgresql'},default='a')['default']=='a'

def _healthy():
    r=registry();r.health_report=lambda names:{k:{'healthy':k=='a'} for k in names};return m.connection_select_healthy(r)
def _quorum():
    r=registry();r.health_report=lambda names:{k:{'healthy':k=='a'} for k in names};return m.connection_require_quorum(r,1)
def _transaction():
    from contextlib import contextmanager
    r=registry();r.require_healthy=lambda names:True
    @contextmanager
    def transaction(name): yield 5
    r.transaction=transaction
    return m.connection_transaction_gate(r,'a',lambda s:s)
