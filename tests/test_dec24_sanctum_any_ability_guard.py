import json
from contextlib import contextmanager
from itertools import repeat
from types import SimpleNamespace
import pytest
from fastapi import HTTPException
from starlette.requests import Request
from pyweb.sanctum import ScopedTokens,_stored_abilities

RAW="pat_"+"x"*43

class DB:
    def __init__(self,abilities):
        self.abilities=abilities
        self.calls=0
    @contextmanager
    def transaction(self):
        self.calls+=1
        yield self
    def execute(self,stmt):
        return self
    def first(self):
        return (SimpleNamespace(abilities=self.abilities),None,SimpleNamespace(id=1,email="a@example.com"))

def request(*headers):
    return Request({"type":"http","headers":[(b"authorization",v.encode()) for v in headers]})

def test_any_and_all_guard():
    service=ScopedTokens(DB('["read"]'),["read","write"])
    assert service.require_any("read","write")(request("bearer "+RAW))["id"]==1
    with pytest.raises(HTTPException) as exc:
        service.require("read","write")(request("Bearer "+RAW))
    assert exc.value.status_code==403

def test_unknown_requirement_rejected():
    service=ScopedTokens(DB("[]"),["read"])
    with pytest.raises(ValueError):
        service.require_any("write")

@pytest.mark.parametrize("value",["null","{}","[1]","[[]]","[","[]"])
def test_corrupt_storage_denies(value):
    service=ScopedTokens(DB(value),["read"])
    with pytest.raises(HTTPException) as exc:
        service.require_any("read")(request("Bearer "+RAW))
    assert exc.value.status_code==403

def test_catalog_bound_and_string_rejection():
    with pytest.raises(ValueError):
        ScopedTokens(None,repeat("read"))
    with pytest.raises(ValueError):
        ScopedTokens(None,"read")

def test_catalog_removal_and_strict_header():
    db=DB('["write","read"]')
    service=ScopedTokens(db,["read"])
    assert _stored_abilities(db.abilities,service.allowed)=={"read"}
    for headers in [("Bearer "+RAW,"Bearer "+RAW),("Bearer PAT_"+"x"*43,)]:
        with pytest.raises(HTTPException) as exc:
            service.require("read")(request(*headers))
        assert exc.value.status_code==401
    assert db.calls==0
