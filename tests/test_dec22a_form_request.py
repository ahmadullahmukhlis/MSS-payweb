import pytest
from contextlib import nullcontext
from pyweb.form_request import *
class Form:
    def validate(self,data):return dict(data)
    def authorize(self,user,request):
        if user is None:raise HTTPException(403)
    async def resolve(self,user,request):
        self.authorize(user,request);return {"a":1}
F=Form()
def test_registry():
    with pytest.raises(ValueError):form_rule_registry({"x":1})
def test_errors():assert form_cross_errors({"a":1},{"a":lambda _:"bad"})=={"a":["bad"]}
def test_validate():
    with pytest.raises(ValidationError):form_cross_validate(F,{"a":1},{"a":lambda _:"bad"})
def test_same():assert form_same_fields("a","b")({"a":1,"b":1}) is None
def test_order():assert form_ordered_fields("a","b")({"a":2,"b":1}) is not None
def test_required():assert form_required_when("a",lambda _:True)({}) is not None
def test_result():assert not form_cross_result(F,{},{"a":lambda _:"bad"})["valid"]
def test_dependency():
    import asyncio
    with pytest.raises(HTTPException) as e:asyncio.run(form_cross_dependency(F,lambda:1,{"a":lambda _:"bad"})(None,1))
    assert e.value.status_code==422
def test_action():
    with pytest.raises(HTTPException):form_authorized_action(F,None,None,{},lambda *_:pytest.fail("action called"),rules={"a":lambda _:None})
def test_transaction():
    class DB:
        def transaction(self):return nullcontext("session")
    assert form_transaction_action(DB(),F,1,None,{"a":1},lambda s,u,v:(s,u,v["a"]),rules={"a":lambda _:None})==("session",1,1)
