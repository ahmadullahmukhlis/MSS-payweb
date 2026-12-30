from contextlib import contextmanager
import pytest
from pyweb.authorization import Authorization


@pytest.mark.parametrize("method,identity",[("sync_roles",1),("sync_role_permissions","member")])
def test_synchronization_closes_results_before_next_operation(method,identity):
    results=[]
    class Result:
        closed=False
        def __iter__(self):return iter(["old"])
        def close(self):self.closed=True
    class Session:
        def scalar(self,stmt):return object()
        def get(self,*args):return object()
        def scalars(self,stmt):
            result=Result()
            results.append(result)
            return result
        def execute(self,stmt):
            assert all(r.closed for r in results)
            result=Result()
            results.append(result)
            return result
        def add(self,row):assert all(r.closed for r in results)
    class DB:
        @contextmanager
        def transaction(self):
            yield Session()
            assert all(r.closed for r in results)
    result=getattr(Authorization(DB()),method)(identity,["new"])
    assert result=={"added":("new",),"removed":("old",)}
    assert len(results)==2
