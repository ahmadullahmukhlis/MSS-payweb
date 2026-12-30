from contextlib import contextmanager
from types import SimpleNamespace
import pytest
from pyweb.security import Sessions


@pytest.mark.parametrize("ids",[[],["a","b"]])
def test_prune_closes_selection_before_mutation(ids):
    class Result:
        closed=False
        rowcount=1
        def __iter__(self):return iter(ids)
        def close(self):self.closed=True
    selected=Result()
    removed=Result()
    class Session:
        def scalars(self,statement):return selected
        def execute(self,statement):
            assert selected.closed
            return removed
    class DB:
        @contextmanager
        def transaction(self):yield Session()
    owner=SimpleNamespace(db=DB(),_user_selection=lambda ids:ids)
    assert Sessions.prune_user_batch(owner,1,limit=1)=={"removed":int(bool(ids)),"more":bool(ids)}
    assert selected.closed
    assert removed.closed is bool(ids)
    assert Sessions.revoke_tokens(owner,1,[])==0
