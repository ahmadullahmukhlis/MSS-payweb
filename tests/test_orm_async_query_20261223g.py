import asyncio
from unittest.mock import AsyncMock,Mock
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Model
from pyweb.orm_async_query import async_query
class ExampleAsyncQueryG(Model):
    __tablename__="example_async_query_g"
    id:Mapped[int]=mapped_column(primary_key=True)
    label:Mapped[str]
def test_query():
    s=Mock();s.scalars=AsyncMock()
    s.scalars.return_value=Mock()
    s.scalars.return_value.first.return_value="row"
    s.scalar=AsyncMock(return_value=2)
    q=async_query(ExampleAsyncQueryG,s)
    assert q.where_equal(label="a") is not q
    assert asyncio.run(q.find(1))=="row"
    assert asyncio.run(q.count())==2
    assert "ORDER BY" in str(q.order("label").statement)
