import pytest
from pyweb.security import Signer


def test_allowlist_cannot_change_during_token_verification(monkeypatch):
    signer=Signer(b"x"*32)
    token=signer.sign_for("test",{"role":"user","extra":1})
    fields=["role"]
    original=signer.verify_object
    def mutate(*args,**kwargs):
        fields.append("extra")
        return original(*args,**kwargs)
    monkeypatch.setattr(signer,"verify_object",mutate)
    with pytest.raises(ValueError,match="Unexpected signed fields"):
        signer.verify_allowed_fields("test",token,fields)
    fields[:]=["role"]
    with pytest.raises(ValueError,match="Unexpected signed fields"):
        signer.verify_exact_fields("test",token,fields)
    assert signer.verify_exact_fields("test",token,["role","extra"])=={"role":"user","extra":1}
