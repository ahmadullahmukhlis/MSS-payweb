from contextlib import contextmanager
from types import SimpleNamespace
import pytest
from pyweb.database_transaction_rollback_hooks import OnRollback

def test_rollback_callbacks_reject_awaitables_and_continue():
    @contextmanager
    def transaction():yield object()
    hooks=OnRollback(SimpleNamespace(transaction=transaction))
    seen=[]
    async def invalid():return 1
    with pytest.raises(ExceptionGroup) as error:
        with hooks.transaction() as (session,defer):
            defer(lambda:seen.append("cleanup"))
            defer(invalid)
            raise ValueError("operation failed")
    assert seen==["cleanup"]
    assert isinstance(error.value.exceptions[0],ValueError)
    assert isinstance(error.value.exceptions[1],TypeError)
