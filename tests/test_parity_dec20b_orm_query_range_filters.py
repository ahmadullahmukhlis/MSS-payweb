from itertools import repeat
import pytest
from sqlalchemy import select, literal
from pyweb.orm_query_range_filters import apply_ranges

def test_bounded_ranges():
    with pytest.raises(ValueError):
        apply_ranges(select(literal(1)),{},repeat(("x",1,2)))
    col=literal(2)
    stmt=apply_ranges(select(col),{"x":col},[("x",1,3)])
    assert len(stmt._where_criteria)==2
