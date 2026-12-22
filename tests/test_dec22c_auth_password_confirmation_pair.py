import pytest
from pyweb.auth_password_confirmation_pair import *
D={"password":"a"*20,"password_confirmation":"a"*20,"current_password":"old"}
def test_fields():assert "token" in password_form_fields()
def test_redact():assert password_redacted_form({**D,"token":"x","name":"u"})=={"name":"u"}
def test_keys():
    with pytest.raises(ValueError):password_form_validate_keys({**D,"extra":1})
def test_verified():assert password_change_verified(D,"stored",lambda *_:True)=="a"*20
def test_cas():assert password_change_cas(D,"stored",lambda *_:True,lambda _:"new",lambda *_:True)
def test_service():assert password_change_cas_service(lambda _:"stored",lambda *_:True,lambda _:"new",lambda *_:True)(1,D)
def test_error():assert password_pair_public_error().status_code==422
def test_token():
    with pytest.raises(ValueError):password_reset_token({"token":"a\nb"})
def test_reset():assert password_reset_checked({**D,"token":"abc"},lambda *_:True,lambda _:"new")
def test_result():assert password_change_public_result(True).headers["cache-control"]=="no-store"
