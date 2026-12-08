import pytest
from pydantic import BaseModel
from pyweb.reactive import Components
from pyweb.reactive_component_action_contract import ComponentContracts
class Input(BaseModel):
    value:int
def test_contract():
    components=Components(lambda u,n:True)
    contract=ComponentContracts(components,{"Counter":["increment"]})
    assert contract.missing()=={"Counter":None}
    components.register("Counter","{{ value }}",lambda u:{"value":1},{"increment":(Input,lambda u,d:None)})
    contract.require_complete()
    with pytest.raises(RuntimeError):ComponentContracts(components,{"Counter":["reset"]}).require_complete()
