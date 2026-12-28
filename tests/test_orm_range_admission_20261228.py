import pytest
from decimal import Decimal
from sqlalchemy import column,select,table
from pyweb import orm_query_range_filters as m

t=table("items",column("price"))
cols={"price":t.c.price}

@pytest.mark.parametrize("rows",["abc",{"price":(1,2)},None,[("price",1)],[([],1,2)]])
def test_inventory_rejected(rows):
    with pytest.raises(ValueError):m.apply_ranges(select(t),cols,rows)

@pytest.mark.parametrize("value",[True,float("nan"),float("inf"),Decimal("NaN"),column("other")])
def test_nonliteral_or_nonfinite_rejected(value):
    with pytest.raises(ValueError):m.range_bounds(value,None)
    with pytest.raises(ValueError):m.apply_ranges(select(t),cols,[("price",value,None)])

def test_incompatible_bounds():
    with pytest.raises(ValueError):m.range_bounds(1,"two")
    with pytest.raises(ValueError):m.range_contains(m.range_bounds(1,2),"two")

def test_typed_document_shape():
    for value in ([],{"lower":1},{"lower":1,"upper":2,"extra":True}):
        with pytest.raises(ValueError):m.range_typed_filters(select(t),cols,{"price":value},{"price":int})

def test_complement_respects_open_and_null_bounds():
    q=m.range_complement_filter(select(t),t.c.price,m.range_bounds(1,5,inclusive_lower=False),include_null=True)
    sql=str(q)
    assert "<=" in sql and ">" in sql and "IS NULL" in sql
