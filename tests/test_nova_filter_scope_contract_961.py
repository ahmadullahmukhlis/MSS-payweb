from types import SimpleNamespace
from unittest.mock import Mock
from fastapi import HTTPException
import pytest
from pyweb.nova_resources import AdminResources
from pyweb.nova_filters import filtered_page

@pytest.mark.parametrize("scope",[True,False,None])
def test_filtered_listing_requires_explicit_scope(scope):
    service=object.__new__(AdminResources);service.db=Mock()
    service.resources={"items":SimpleNamespace(fields=("title",),authorize=lambda *a:True,scope=lambda u:scope)}
    with pytest.raises(HTTPException) as exc:
        filtered_page(service,1,"items",{},allowed={})
    assert exc.value.status_code==403
    service.db.transaction.assert_not_called()
