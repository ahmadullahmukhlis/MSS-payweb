from itertools import repeat
import pytest
from sqlalchemy import select,literal
from pyweb.orm_query_null_policy import apply_null_filters

def test_null_filter_budget():
    col=literal(1)
    stmt=select(col)
    assert len(apply_null_filters(stmt,{"a":col},[("a",True)])._where_criteria)==1
    with pytest.raises(ValueError):apply_null_filters(stmt,{"a":col},repeat(("a",True)))
