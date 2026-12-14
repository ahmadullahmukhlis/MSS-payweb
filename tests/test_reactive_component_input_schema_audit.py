import pytest
from pydantic import BaseModel,ConfigDict
from pyweb.reactive import Components
from pyweb.reactive_component_input_schema_audit import permissive_actions,require_strict_schemas
class Loose(BaseModel):value:int
class Strict(BaseModel):
    model_config=ConfigDict(extra="forbid")
    value:int
def test_audit():
    c=Components(lambda u,n:True)
    c.register("Demo","ok",lambda u:{},{"loose":(Loose,lambda u,d:None),"strict":(Strict,lambda u,d:None)})
    assert permissive_actions(c)==[("Demo","loose")]
    with pytest.raises(RuntimeError):require_strict_schemas(c)
