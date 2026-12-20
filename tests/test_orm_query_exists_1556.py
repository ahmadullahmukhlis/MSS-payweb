import pytest
from sqlalchemy import create_engine,select,literal,union_all
from sqlalchemy.exc import MultipleResultsFound,NoResultFound
from sqlalchemy.orm import Session
from pyweb.orm_query_exists import query_exists,query_count,require_one,optional_one
def test_queries():
    with Session(create_engine("sqlite://")) as s:
        one=select(literal(1))
        empty=one.where(literal(False))
        assert query_exists(s,one)
        assert not query_exists(s,empty)
        assert query_count(s,union_all(one,one))==2
        assert optional_one(s,empty) is None
        assert require_one(s,one)==1
        with pytest.raises(NoResultFound): require_one(s,empty)
        with pytest.raises(MultipleResultsFound): optional_one(s,union_all(one,one))
