import pytest
from fastapi.testclient import TestClient
from pyweb.core import Application,Router
from pyweb.core_router_versioned_group import include_version
def test_version():
    parent,child=Router(),Router()
    @child.get("/items")
    def items():return {"version":1}
    include_version(parent,child,"v1")
    assert TestClient(Application(parent)).get("/api/v1/items").json()=={"version":1}
    with pytest.raises(ValueError):include_version(parent,child,"latest")
