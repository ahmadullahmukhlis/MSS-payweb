import asyncio
import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Model
from pyweb.orm_async_query import AsyncQuery

class Item(Model):
    __tablename__="async_distinct_visibility"
    id:Mapped[int]=mapped_column(primary_key=True)
    secret:Mapped[str]
    __hidden__=("private",)
    private:Mapped[str]

def test_hidden_fields_denied_before_io():
    query=AsyncQuery(Item,None)
    for field in ("secret","private","unknown"):
        with pytest.raises(ValueError):asyncio.run(query.distinct_values(field))
