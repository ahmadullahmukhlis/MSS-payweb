import pytest
from itertools import repeat
from pyweb.database import Database
from pyweb.database_connection_readiness_matrix import check_connections
@pytest.fixture
def registry():
    db=Database('sqlite://')
    class Registry:
        def connection(self,name):return {'a':db,'b':db}[name]
    yield Registry()
    db.engine.dispose()

def test_ready(registry):
    assert check_connections(registry,names=['a'])=={'ready':True,'connections':{'a':True}}

def test_missing(registry):
    assert not check_connections(registry,names=['missing'])['ready']

def test_optional(registry):
    assert check_connections(registry,names=['a','missing'],optional=['missing'])=={'ready':True,'connections':{'a':True,'missing':False}}

def test_required(registry):
    assert not check_connections(registry,names=['a','missing'],optional=['a'])['ready']

def test_order(registry):
    assert list(check_connections(registry,names=['b','a'])['connections'])==['b','a']

def test_duplicate(registry):
    with pytest.raises(ValueError):check_connections(registry,names=['a','a'])

def test_unknown_optional(registry):
    with pytest.raises(ValueError):check_connections(registry,names=['a'],optional=['b'])

def test_scalar(registry):
    with pytest.raises(ValueError):check_connections(registry,names='a')

def test_empty(registry):
    with pytest.raises(ValueError):check_connections(registry,names=[])

def test_infinite(registry):
    with pytest.raises(ValueError):check_connections(registry,names=repeat('a'))
