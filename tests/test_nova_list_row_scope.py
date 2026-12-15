from types import SimpleNamespace
from unittest.mock import Mock
from fastapi import HTTPException
import pytest
from pyweb.nova_resources import AdminResources

@pytest.mark.parametrize("scope",[True,False,None])
def test_listing_rejects_boolean_scope(scope):
    service=object.__new__(AdminResources);service.db=Mock()
    service.resources={"records":SimpleNamespace(authorize=lambda *a:True,scope=lambda u:scope)}
    with pytest.raises(HTTPException) as e:service.page(7,"records")
    assert e.value.status_code==403
    service.db.transaction.assert_not_called()
