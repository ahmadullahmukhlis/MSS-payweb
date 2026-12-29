import pytest
from contextlib import contextmanager
from pyweb.database import Database


@pytest.mark.parametrize("name",["scalar","scalar_or_none","first_row","execute"])
@pytest.mark.parametrize("broken",[False,True])
def test_single_result_cleanup_before_transaction_exit(name,broken):
    class Result:
        closed=False
        def read(self):
            if broken:raise RuntimeError("read failed")
            return 7
        scalar_one=read
        scalar_one_or_none=read
        @property
        def rowcount(self):
            return self.read()
        def mappings(self):
            return self
        def first(self):
            return {"id":self.read()}
        def close(self):
            self.closed=True
    result=Result()
    class Session:
        def execute(self,*args):
            return result
    class DB:
        @contextmanager
        def transaction(self):
            try:yield Session()
            finally:assert result.closed
    method=getattr(Database,name)
    if broken:
        with pytest.raises(RuntimeError,match="read failed"):
            method(DB(),None)
    else:
        assert method(DB(),None)==({"id":7} if name=="first_row" else 7)
