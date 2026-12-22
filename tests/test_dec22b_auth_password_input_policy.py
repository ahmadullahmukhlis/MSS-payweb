import asyncio,pytest
from pyweb.auth_password_input_policy import *
P=PasswordPolicy();S="a"*15;C={"a":P.policy_description()}
def test_tightens():assert password_policy_tightens(P,P.with_minimum(16))
def test_require():
    with pytest.raises(ValueError):password_policy_require_tightening(P,P.with_minimum(8))
def test_effective():assert password_policy_effective(C,["a"])==P
def test_changes():assert password_policy_registry_changes(C,{"a":P.with_minimum(8).policy_description()})["weakened"]==("a",)
def test_registry():assert password_policy_require_registry(C,C)["weakened"]==()
def test_async():
    async def blocked(_):return True
    with pytest.raises(ValueError):asyncio.run(password_async_validate(P,S,blocklist=blocked))
def test_confirm():assert asyncio.run(password_async_confirm(P,S,S))==S
def test_change():assert asyncio.run(password_async_change(P,S,S,verify_current=lambda:True,matches_current=lambda _:False,hash_password=lambda _:"hash",persist=lambda _:True))
def test_document():assert password_policy_public_document(P)["confirmation_required"]
def test_digest():assert len(password_policy_digest(P))==64
