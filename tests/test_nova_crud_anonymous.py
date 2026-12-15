import pytest
from types import SimpleNamespace
from fastapi import HTTPException
from pyweb.nova_crud import CRUD

def test_anonymous_mutation_never_invokes_policy_or_callback():
    service=CRUD.__new__(CRUD)
    def unexpected(*args):pytest.fail("Anonymous operation reached policy")
    service.resources=SimpleNamespace(resources={"rows":SimpleNamespace(authorize=unexpected)})
    service.mutations={("rows",op):SimpleNamespace(validate=unexpected,handler=unexpected) for op in ("create","update","delete")}
    for op in ("create","update","delete"):
        with pytest.raises(HTTPException) as caught:
            service.execute(None,"rows",op,{},identity=1)
        assert caught.value.status_code==401
