import pytest
from pyweb.security import Signer


def test_verification_contract_is_stable_during_decoding(monkeypatch):
    signer=Signer(b"x"*32)
    token=signer.sign_for("test",{"role":"user","level":1})
    types={"role":int}
    expected={"role":"admin"}
    verify=signer.verify_required_fields
    def mutate(*args,**kwargs):
        types["role"]=str
        expected["role"]="user"
        return verify(*args,**kwargs)
    monkeypatch.setattr(signer,"verify_required_fields",mutate)
    with pytest.raises(ValueError,match="Unexpected signed field type"):
        signer.verify_typed_fields("test",token,types)
    expected["role"]="admin"
    with pytest.raises(ValueError,match="Unexpected signed value"):
        signer.verify_fields_equal("test",token,expected)
    assert signer.verify_typed_fields("test",token,{"role":str})["role"]=="user"
