import pytest
from pyweb.mcp_client import Tools
def test_capacity():
    t=Tools(None,["read"],concurrency=1,max_pending=2)
    assert t.require_admission_capacity(2)["available_admissions"]==2
    t._pending=1
    with pytest.raises(OverflowError):t.require_admission_capacity(2)
    with pytest.raises(ValueError):t.require_admission_capacity(True)
