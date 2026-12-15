from types import SimpleNamespace
from unittest.mock import Mock
import pytest
from pyweb.nova_resources import AdminResources

def test_cursor_overflow_never_queries():
    service=object.__new__(AdminResources)
    service.db=Mock()
    service.resources={"users":SimpleNamespace(authorize=lambda *args:True)}
    with pytest.raises(ValueError,match="Invalid page"):
        service.page(1,"users",after=2**63)
    service.db.transaction.assert_not_called()
