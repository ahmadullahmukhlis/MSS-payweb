import pytest
from sqlalchemy import table,column,select
from pyweb.orm_query_null_policy import apply_null_filters
def test_null():
    t=table("items",column("name"))
    q=select(t)
    cols={"name":t.c.name}
    assert "IS NULL" in str(apply_null_filters(q,cols,[("name",True)]))
    assert "IS NOT NULL" in str(apply_null_filters(q,cols,[("name",False)]))
    assert str(apply_null_filters(q,cols,[]))==str(q)
    with pytest.raises(ValueError): apply_null_filters(q,cols,[("bad",True)])
    with pytest.raises(ValueError): apply_null_filters(q,cols,[("name",1)])
