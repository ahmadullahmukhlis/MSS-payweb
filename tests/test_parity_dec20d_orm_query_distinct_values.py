from itertools import repeat
import pytest
from sqlalchemy import select,literal
from pyweb.orm_query_distinct_values import distinct_values

def test_distinct_limits():
    column=literal(1)
    stmt=distinct_values(select(column).limit(2),[column],maximum=10)
    assert stmt._limit_clause.value==2
    with pytest.raises(ValueError):distinct_values(select(column),repeat(column))
