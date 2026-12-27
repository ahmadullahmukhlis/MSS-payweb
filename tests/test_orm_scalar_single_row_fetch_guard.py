from types import SimpleNamespace
from sqlalchemy import select
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Model
from pyweb.orm_query_scalar_subquery import scalar_subquery
import pytest
class Item(Model):
    __tablename__="scalar_fetch_policy"
    id:Mapped[int]=mapped_column(primary_key=True)
def test_fetch_window():
    q=SimpleNamespace(model=Item,_select=lambda:select(Item).order_by(Item.id).fetch(1))
    assert "FETCH FIRST" in str(scalar_subquery(q,"id"))
    with pytest.raises(ValueError,match="FETCH"):scalar_subquery(q,"id",single_row=True)
    q._select=lambda:select(Item).limit(0)
    assert scalar_subquery(q,"id",single_row=True).element._limit_clause.value==0
