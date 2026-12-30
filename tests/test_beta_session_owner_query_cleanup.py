from contextlib import contextmanager
from types import SimpleNamespace
import pytest
from pyweb.security import Sessions


@pytest.mark.parametrize("count",[0,1])
def test_owner_revocation_closes_result(count):
    class Result:
        closed=False
        rowcount=count
        def close(self):self.closed=True
    result=Result()
    class DB:
        @contextmanager
        def transaction(self):
            try:yield SimpleNamespace(execute=lambda stmt:result)
            finally:assert result.closed
    assert Sessions.revoke_token(SimpleNamespace(db=DB()),1,"x"*43)==bool(count)


@pytest.mark.parametrize("broken",[False,True])
def test_expiry_report_closes_result(broken):
    class Result:
        closed=False
        def __iter__(self):
            if broken:raise RuntimeError("read failed")
            return iter([100,200])
        def close(self):self.closed=True
    result=Result()
    class DB:
        @contextmanager
        def transaction(self):
            try:yield SimpleNamespace(scalars=lambda stmt:result)
            finally:assert result.closed
    owner=SimpleNamespace(db=DB())
    if broken:
        with pytest.raises(RuntimeError,match="read failed"):Sessions.active_expirations(owner,1)
    else:assert Sessions.active_expirations(owner,1)==[100,200]
