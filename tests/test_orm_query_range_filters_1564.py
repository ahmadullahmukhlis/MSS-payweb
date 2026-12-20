import pytest
from sqlalchemy import select,table,column
from pyweb.orm_query_range_filters import apply_ranges
def test_ranges():
    t=table("items",column("price"))
    q=select(t)
    cols={"price":t.c.price}
    assert ">=" in str(apply_ranges(q,cols,[("price",1,None)]))
    assert "<=" in str(apply_ranges(q,cols,[("price",None,5)]))
    assert "AND" in str(apply_ranges(q,cols,[("price",1,5)]))
    with pytest.raises(ValueError): apply_ranges(q,cols,[("price",5,1)])
    with pytest.raises(ValueError): apply_ranges(q,cols,[("bad",1,2)])
