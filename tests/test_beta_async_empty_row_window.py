import asyncio
import pytest
from sqlalchemy import select,literal
from pyweb.database_async_session import async_first_row,async_exists,async_select_rows,async_stream_rows,async_sole_row


def test_empty_windows_validate_projection_without_session_access():
    async def run():
        statement=select(literal(1).label("id")).limit(0)
        assert await async_first_row(object(),statement) is None
        assert not await async_exists(object(),statement)
        assert await async_select_rows(object(),statement)==[]
        assert [row async for row in async_stream_rows(object(),statement)]==[]
        with pytest.raises(ValueError,match="Expected exactly one row"):
            await async_sole_row(object(),statement)
        ambiguous=select(literal(1).label("id"),literal(2).label("id")).limit(0)
        with pytest.raises(ValueError,match="Ambiguous projected column labels"):
            await async_first_row(object(),ambiguous)
    asyncio.run(run())
