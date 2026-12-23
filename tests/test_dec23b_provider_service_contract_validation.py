from pyweb.core_provider_startup_contract import *
from types import SimpleNamespace
from pyweb.container import Container
def app():
    c=Container();c.instance("db",1);c.instance("cache","x");return SimpleNamespace(container=c)

def test_keys():
    assert ServiceContract({"db":int}).keys()==("db",)

def test_merge():
    assert ServiceContract({"db":int}).merge(ServiceContract({"cache":str})).keys()==("db","cache")

def test_select():
    assert ServiceContract({"db":int,"cache":str}).select(["db"]).keys()==("db",)

def test_without():
    assert ServiceContract({"db":int}).without(["db"]).keys()==()

def test_binding_report():
    assert ServiceContract({"db":int}).binding_report(app())=={"db":{"bound":True,"expected":"int"}}

def test_missing_bindings():
    assert ServiceContract({"missing":int}).missing_bindings(app())==("missing",)

def test_require_bindings():
    assert isinstance(ServiceContract({"db":int}).require_bindings(app()),ServiceContract)

def test_resolve_services():
    assert ServiceContract({"db":int}).resolve_services(app())=={"db":1}

def test_check_types():
    assert ServiceContract({"db":int}).check_types({"db":"bad"})=={"db":False}

def test_contract_diff():
    assert ServiceContract({"db":int}).contract_diff(ServiceContract({"db":str}))["changed"]==("db",)
