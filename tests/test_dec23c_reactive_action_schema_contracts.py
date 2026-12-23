from pyweb.reactive_component_action_contract import *
from pydantic import BaseModel
class Payload(BaseModel): n:int
def registry():
    c=Components(lambda *a:True);c.register("cart","{{n}}",lambda u:{"n":1},{"add":(Payload,lambda u,p:None)});return c
def authorized_test():
    c=registry();c.authorize_action=lambda *a:True
    return component_require_action(c,"cart","add",actor="u") is Payload

def test_component_names():
    assert component_names(registry())==("cart",)

def test_component_actions():
    assert component_actions(registry(),"cart")==("add",)

def test_component_action_schema():
    assert component_action_schema(registry(),"cart","add") is Payload

def test_component_action_fields():
    assert component_action_fields(registry(),"cart","add")==("n",)

def test_component_action_validate():
    assert component_action_validate(registry(),"cart","add",{"n":2}).n==2

def test_component_action_document():
    assert "n" in component_action_document(registry(),"cart")["add"]["properties"]

def test_component_contract_inventory():
    assert component_contract_inventory(registry())=={"cart":("add",)}

def test_component_contract_report():
    assert component_contract_report(registry(),{"cart":["add"]})["ready"]

def test_component_contract_diff():
    assert component_contract_diff(registry(),registry())["actions"]=={}

def test_component_require_action():
    assert authorized_test()
