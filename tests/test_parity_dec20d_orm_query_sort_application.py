from sqlalchemy import select,literal
from pyweb.orm_query_sort_application import apply_sort

def test_null_order():
    col=literal(1).label("x")
    stmt=apply_sort(select(col),{"x":col},[("x",True)],nulls="last")
    assert "DESC NULLS LAST" in str(stmt)
