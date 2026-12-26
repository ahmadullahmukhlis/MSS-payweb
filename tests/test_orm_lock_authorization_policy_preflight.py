import pytest
from types import SimpleNamespace
from pyweb.orm_query_locking_read import lock_authorized

def test_invalid_lock_mode_precedes_policy():
    calls=[]
    query=SimpleNamespace(model=object)
    with pytest.raises(ValueError):
        lock_authorized(query,actor="owner",authorize=lambda *args:calls.append(args) or True,nowait=True,skip_locked=True)
    assert calls==[]
    with pytest.raises(PermissionError):
        lock_authorized(query,actor="owner",authorize=lambda *args:False)
