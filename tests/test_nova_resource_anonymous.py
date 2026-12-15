import pytest
from fastapi import HTTPException
from types import SimpleNamespace
from pyweb.nova_resources import AdminResources
def test_anonymous_list_cannot_reach_resource_policy():
    service=AdminResources.__new__(AdminResources)
    def unexpected(*args):pytest.fail("Anonymous request reached policy")
    service.resources={"records":SimpleNamespace(authorize=unexpected,scope=unexpected)}
    for operation in (lambda:service.list_resources(None),lambda:service.page(None,"records")):
        with pytest.raises(HTTPException) as e:operation()
        assert e.value.status_code==401
