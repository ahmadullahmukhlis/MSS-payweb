import asyncio
from decimal import Decimal, localcontext
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Model, Query
from pyweb.orm_async_query import AsyncQuery


class BetaDecimalAdjustment(Model):
    __tablename__ = "beta_decimal_adjustment"
    id: Mapped[int] = mapped_column(primary_key=True)


def test_async_decrement_preserves_decimal_digits(monkeypatch):
    class Session:
        def in_transaction(self):
            return True

        async def run_sync(self, callback):
            return callback(object())

    def increment(self, name, amount, *, allowed):
        return amount

    monkeypatch.setattr(Query, "increment", increment)
    with localcontext() as context:
        context.prec = 3
        amount = Decimal("12345.6789")
        query = AsyncQuery(BetaDecimalAdjustment, Session())
        assert asyncio.run(query.decrement("amount", amount, allowed=["amount"])) == Decimal("-12345.6789")
