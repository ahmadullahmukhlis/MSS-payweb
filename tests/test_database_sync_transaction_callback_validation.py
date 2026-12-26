from contextlib import contextmanager
from types import SimpleNamespace
import pytest
from pyweb.database_transactions import run_transaction

def test_async_callback_rolls_back():
    events=[]
    @contextmanager
    def transaction():
        try:
            yield object()
        except BaseException:
            events.append("rollback")
            raise
        else:events.append("commit")
    db=SimpleNamespace(transaction=transaction)
    async def wrong(session):return 1
    with pytest.raises(TypeError):run_transaction(db,wrong)
    assert events==["rollback"]
    assert run_transaction(db,lambda s:2)==2
    assert events==["rollback","commit"]
