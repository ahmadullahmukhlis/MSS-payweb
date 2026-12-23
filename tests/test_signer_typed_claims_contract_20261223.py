
import pytest
from pyweb.security import Signer

def test_claims():
    s=Signer(b"x"*32)
    token=s.sign_claims("invite",{"id":1},audience="web")
    assert s.verify_claims("invite",token,audience="web")=={"id":1}
    with pytest.raises(ValueError):
        s.verify_claims("invite",token,audience="admin")
    token=s.sign_for("data",{"id":1,"active":True})
    assert s.verify_required_fields("data",token,["id"])["id"]==1
    assert s.verify_exact_fields("data",token,["id","active"])["active"]
    assert s.verify_typed("data",token,dict)["id"]==1
    assert s.verify_typed_fields("data",token,{"id":int,"active":bool},exact=True)["id"]==1
    assert s.verify_fields_equal("data",token,{"id":1})["id"]==1
    assert s.verify_with("data",token,lambda v:v["active"])["active"]
    with pytest.raises(ValueError):
        s.verify_typed_fields("data",token,{"active":int})
    with pytest.raises(ValueError):
        s.verify_exact_fields("data",token,["id"])

def test_subject():
    s=Signer(b"x"*32)
    token=s.sign_subject("download","user")
    assert s.verify_subject("download",token,"user")=="user"
    with pytest.raises(ValueError):
        s.verify_subject("download",token,"other")
