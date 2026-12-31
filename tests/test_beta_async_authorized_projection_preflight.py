import asyncio
import pytest
from sqlalchemy import select, literal
from pyweb.database_async_session import async_authorized_rows


def test_ambiguous_projection_is_rejected_before_policy():
    def authorize(actor):
        raise AssertionError("Policy must not run for invalid projection")

    statement = select(literal(1).label("duplicate"), literal(2).label("duplicate"))
    with pytest.raises(ValueError, match="Ambiguous projected column labels"):
        asyncio.run(async_authorized_rows(None, statement, actor=1, authorize=authorize))
