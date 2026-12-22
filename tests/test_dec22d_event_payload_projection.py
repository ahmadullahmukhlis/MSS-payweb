import pytest
from pyweb.event_payload_projection import *
C=typed_projection_contract(projection_schema(["id","name"],required=["id"]),{"id":int},{"name":str.upper})
R={"id":1,"name":"a","private":"secret"}
def test_contract():assert C["types"]=={"id":int}
def test_validate():
    with pytest.raises(ValueError):typed_projection_validate({"id":True},C)
def test_apply():assert typed_projection_apply(R,C)=={"id":1,"name":"A"}
def test_encode():assert b"secret" not in typed_projection_encode(R,C)
def test_batch():assert len(typed_projection_batch([R],C))==1
def test_report():assert typed_projection_report(R,C)["types"]["id"]=="int"
def test_registry():assert "x" in typed_projection_registry({"x":C})
def test_named():assert typed_projection_named(R,{"x":C},"x")["name"]=="A"
def test_auth():
    with pytest.raises(PermissionError):typed_projection_authorized(R,C,actor=1,authorize=lambda *_:False)
def test_handler():assert typed_projection_handler(lambda p:p["id"],C)(R)==1
