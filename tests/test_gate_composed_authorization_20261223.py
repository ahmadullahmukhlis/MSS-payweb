
import pytest
from fastapi import HTTPException
from pyweb.services import Gate

def test_gate_composition():
    gate=Gate()
    gate.define_many({"read":lambda u:u=="user","write":lambda u:False})
    assert gate.require_defined(["read"])==("read",)
    gate.define_all_of("all",["read","write"])
    gate.define_any_of("any",["read","write"])
    gate.define_alias("alias","read")
    assert not gate.allows("all","user")
    assert gate.allows("any","user")
    assert gate.allows("alias","user")
    assert gate.authorize_all(["read","alias"],"user")
    assert gate.execute_authorized("read","user",lambda:42)==42
    with pytest.raises(HTTPException):
        gate.execute_authorized("write","user",lambda:pytest.fail("unauthorized execution"))
    gate.define("owner",lambda u,r:u==r)
    assert gate.decisions_for_resources("owner","a",["a","b"])==(True,False)
    assert gate.filter_authorized("owner","a",["a","b"])==("a",)
    assert gate.forget_many(["read","missing"])==("read",)
    assert not gate.allows("alias","user")
