import pytest
from sqlalchemy import table,column,select
from pyweb.orm_query_sort_application import apply_sort
def test_sort():
    t=table("items",column("id"),column("name"))
    cols={"id":t.c.id,"name":t.c.name}
    assert "ORDER BY items.name DESC" in str(apply_sort(select(t),cols,[("name",True)]))
    assert "items.name ASC, items.id ASC" in str(apply_sort(select(t),cols,[("name",False)],tie_breaker="id"))
    assert "ORDER BY" not in str(apply_sort(select(t).order_by(t.c.id),cols,[]))
    with pytest.raises(ValueError): apply_sort(select(t),cols,[("bad",True)])
    with pytest.raises(ValueError): apply_sort(select(t),cols,[("id",True),("id",False)])
