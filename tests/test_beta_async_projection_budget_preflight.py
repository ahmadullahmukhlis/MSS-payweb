import asyncio
import pytest
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Model
from pyweb.orm_async_query import AsyncQuery


class BetaPolicyBudgetModel(Model):
    __tablename__ = "beta_policy_budget_model"
    id: Mapped[int] = mapped_column(primary_key=True)


@pytest.mark.parametrize("maximum", [0, True, 10001])
def test_invalid_projection_budget_never_calls_policy(maximum):
    def policy(*args):
        raise AssertionError("Policy must not be called")

    query = AsyncQuery(BetaPolicyBudgetModel, None)
    with pytest.raises(ValueError, match="Invalid row budget"):
        asyncio.run(query.authorized_fields("id", actor=1, authorize=policy, maximum=maximum))
