import asyncio
import pytest
from pyweb.database_async_session import async_transaction_batch


def test_lazy_callbacks_rejected_before_transaction():
    def factory():
        raise AssertionError("Transaction must not open")

    async def valid(session):
        return 1

    def lazy(session):
        yield 1

    async def async_lazy(session):
        yield 1

    for callback in (lazy, async_lazy):
        with pytest.raises(TypeError, match="Expected asynchronous completed callback"):
            asyncio.run(async_transaction_batch(factory, [valid, callback]))
