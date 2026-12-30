from contextlib import contextmanager
import pytest
from pyweb.queue_callbacks import reconcile,settle_locked,status


@pytest.mark.parametrize("broken",[False,True])
def test_group_inventory_results_close_even_on_failure(broken):
    class Result:
        closed=False
        def __iter__(self):
            if broken:raise RuntimeError("read failed")
            return iter(())
        def close(self):self.closed=True
    class Session:
        def scalars(self,statement):
            self.result=Result()
            return self.result
    class DB:
        @contextmanager
        def transaction(self):
            session=Session()
            try:yield session
            finally:assert session.result.closed
    session=Session()
    if broken:
        with pytest.raises(RuntimeError,match="read failed"):settle_locked(session,"a"*32)
        with pytest.raises(RuntimeError,match="read failed"):reconcile(DB())
        with pytest.raises(RuntimeError,match="read failed"):status(DB(),"a"*32)
    else:
        assert settle_locked(session,"a"*32)==0
        assert reconcile(DB())==0
        assert status(DB(),"a"*32)=={}
    assert session.result.closed
