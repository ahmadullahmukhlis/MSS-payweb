import pytest
from pyweb import auth_password_confirmation_pair as m
P="a-long-password-123"
def form():return {"password":P,"password_confirmation":P,"current_password":"old","token":"abc"}

def test_current_field_cannot_alias_new_password():
    with pytest.raises(ValueError):m.password_change_form(form(),lambda _:pytest.fail("verifier"),current_field="password")

def test_current_password_budget_before_verify():
    for value in ("","x"*4097,"\ud800"):
        with pytest.raises(ValueError):m.password_change_form({**form(),"current_password":value},lambda _:pytest.fail("verifier"))

def test_change_snapshot_resists_callback_mutation():
    data=form()
    def verify(current):
        data["password_confirmation"]="changed"
        return True
    assert m.password_change_form(data,verify)==P

def test_legacy_reset_uses_strict_token_check():
    for token in ("a\nb","a"*2049):
        with pytest.raises(ValueError):m.password_reset_apply({**form(),"token":token},lambda *_:pytest.fail("consume"),lambda _:pytest.fail("hash"))

def test_reset_snapshots_token_before_hash():
    data=form();seen=[]
    def hash_password(password):
        data["token"]="changed"
        return "hash"
    assert m.password_reset_apply(data,lambda token,h:seen.append(token) or True,hash_password)
    assert seen==["abc"]

def test_cas_callbacks_preflight():
    with pytest.raises(TypeError):m.password_change_cas(form(),"stored",lambda *_:pytest.fail("verify"),None,lambda *_:True)
