import asyncio
import inspect
import pytest
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Model
from pyweb.orm_async_query import AsyncQuery


class BetaFieldPolicy(Model):
    __tablename__ = "beta_field_policy"
    id: Mapped[int] = mapped_column(primary_key=True)


def test_nested_policy_coroutine_is_closed_before_denial():
    async def exercise():
        async def deferred():
            return True
        pending = deferred()

        async def authorize(actor, model, name):
            return pending

        query = AsyncQuery(BetaFieldPolicy, None)
        with pytest.raises(PermissionError, match="Projection denied"):
            await query.authorized_fields("id", actor=1, authorize=authorize)
        assert inspect.getcoroutinestate(pending) == inspect.CORO_CLOSED
    asyncio.run(exercise())
