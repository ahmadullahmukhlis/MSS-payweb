import pytest
from itertools import repeat
from sqlalchemy import create_engine,select,literal
from pyweb.orm_query_filter_operators import apply_filters

def test_extended_filters():
    col=literal(5)
    stmt=apply_filters(select(col),{"n":col},[("n","gte",5),("n","lte",6),("n","not_in",[2,3]),("n","is_null",False)])
    with create_engine("sqlite://").connect() as conn:assert conn.execute(stmt).scalar_one()==5
    with pytest.raises(ValueError):apply_filters(select(col),{"n":col},repeat(("n","eq",5)))
