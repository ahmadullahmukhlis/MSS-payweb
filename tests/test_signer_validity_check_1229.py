from pyweb.security import Signer

def test_signature_validity_is_purpose_aware(monkeypatch):
    clock=[100]
    monkeypatch.setattr("pyweb.security.time.time",lambda:clock[0])
    signer=Signer(b"x"*32)
    token=signer.sign_for("email",{"id":1},ttl=5)
    assert signer.is_valid(token,purpose="email")
    assert not signer.is_valid(token,purpose="password")
    assert not signer.is_valid("invalid")
    clock[0]=105
    assert not signer.is_valid(token,purpose="email")
