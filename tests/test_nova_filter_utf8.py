from types import SimpleNamespace
from unittest.mock import Mock
import pytest
from sqlalchemy import column
from pyweb.nova_filters import filtered_page
from pyweb.nova_resources import AdminResources

def test_surrogate_filter_rejected():
    service=object.__new__(AdminResources)
    model=SimpleNamespace(label=column("label"))
    service.resources={"records":SimpleNamespace(authorize=lambda u,a:True,scope=lambda u:column("id")>0,fields=["label"],model=model,pk=column("id"))}
    service.db=Mock()
    with pytest.raises(ValueError,match="encoding"):
        filtered_page(service,1,"records",{"label":"\ud800"},allowed={"label":str})
    service.db.transaction.assert_not_called()
