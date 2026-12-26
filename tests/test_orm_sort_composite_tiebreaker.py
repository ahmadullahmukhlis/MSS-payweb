from sqlalchemy import table,column,select
import pytest
from pyweb.orm_query_sort_application import apply_sort

def test_composite_tiebreaker():
    source=table("items",column("tenant"),column("id"),column("score"))
    stmt=apply_sort(select(source),source.c,[("score",True)],tie_breaker=["tenant","id"])
    assert str(stmt).endswith("ORDER BY items.score DESC, items.tenant ASC, items.id ASC")
    with pytest.raises(ValueError):apply_sort(select(source),source.c,[],tie_breaker=["id","id"])
