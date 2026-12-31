import asyncio
import pytest
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Model
from pyweb.orm_async_query import AsyncQuery


class BetaResourcePreflight(Model):
    __tablename__ = "beta_resource_preflight"
    id: Mapped[int] = mapped_column(primary_key=True)


def test_invalid_resource_projection_fails_before_database_access():
    async def exercise():
        query = AsyncQuery(BetaResourcePreflight, None)
        with pytest.raises(ValueError, match="Invalid field selection"):
            await query.resource_page(fields=["missing"])
    asyncio.run(exercise())
