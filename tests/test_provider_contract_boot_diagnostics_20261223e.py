import pytest
from types import SimpleNamespace
from unittest.mock import Mock
from pyweb.core_provider_startup_contract import ServiceContract
@pytest.fixture
def c():return ServiceContract({'cache':dict,'queue':list})
@pytest.fixture
def app():
    return SimpleNamespace(container=Mock(bound=lambda k:k=='cache',resolve=lambda k:{} if k=='cache' else None))

def test_contract_types(c,app):
    assert c.contract_types()=={'cache':dict,'queue':list}

def test_contract_require_keys(c,app):
    with pytest.raises(ValueError):c.contract_require_keys(['missing'])

def test_contract_with(c,app):
    assert c.contract_with('db',str).keys()==('cache','queue','db')

def test_contract_missing_values(c,app):
    assert c.contract_missing_values({'cache':{}})==('queue',)

def test_contract_invalid_values(c,app):
    assert c.contract_invalid_values({'cache':[]})==('cache',)

def test_contract_require_values(c,app):
    assert c.contract_require_values({'cache':{},'queue':[],'x':1})=={'cache':{},'queue':[]}

def test_contract_readiness(c,app):
    assert c.contract_readiness(app)=={'cache':'ready','queue':'missing'}

def test_contract_require_ready(c,app):
    with pytest.raises(RuntimeError):c.contract_require_ready(app)

def test_contract_execute(c,app):
    assert c.select(['cache']).contract_execute(app,lambda values:len(values))==1

def test_contract_dependency(c,app):
    assert c.contract_dependency('cache',lambda:app)(app)=={}
