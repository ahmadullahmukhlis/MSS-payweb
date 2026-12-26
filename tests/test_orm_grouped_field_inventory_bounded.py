from itertools import repeat
from types import SimpleNamespace
from sqlalchemy import select
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
import pytest
from pyweb.orm_scoped_grouped_aggregation import group_fields,group_metric_statement

class Base(DeclarativeBase):pass
class Item(Base):
    __tablename__="bounded_group_fields"
    id:Mapped[int]=mapped_column(primary_key=True)
    group:Mapped[int]

def test_bounds():
    query=SimpleNamespace(model=Item,_select=lambda:select(Item))
    with pytest.raises(ValueError):group_fields(query,repeat("group"))
    with pytest.raises(ValueError):group_fields(query,b"group")
    for value in (float("nan"),float("inf"),float("-inf")):
        with pytest.raises(ValueError):group_metric_statement(query,["group"],{"count":("count",None)},minimum=("count",value))
