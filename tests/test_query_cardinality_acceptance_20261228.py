import pytest
from sqlalchemy import create_engine,select,literal,union_all
from sqlalchemy.orm import Session
from pyweb import orm_query_exists as m
def test_cardinality_window():
    with Session(create_engine("sqlite://")) as s:
        q=union_all(*[select(literal(i).label("id")) for i in range(5)]).order_by("id").offset(1).limit(3)
        assert m.statement_cardinality(s,q,maximum=2)=={"count":2,"truncated":True}
        assert m.statement_cardinality(s,q,maximum=3)=={"count":3,"truncated":False}
        assert m.statement_cardinality(s,q,maximum=0)=={"count":0,"truncated":True}
def test_required_existence():
    with Session(create_engine("sqlite://")) as s:
        assert m.statement_require_exists(s,select(literal(1)))
        with pytest.raises(LookupError):m.statement_require_exists(s,select(literal(1)).limit(0))
def test_result_cursors_closed():
    class Result:
        closed=False
        def scalar_one(self):return 1
        def close(self):self.closed=True
    class DB:
        def execute(self,stmt):self.result=Result();return self.result
    db=DB()
    assert m.query_count(db,select(literal(1)))==1 and db.result.closed
    assert m.query_exists(db,select(literal(1))) and db.result.closed
    assert m.statement_exact_count(db,select(literal(1)),1) and db.result.closed
def test_bad_key_rejected_for_empty_result():
    with Session(create_engine("sqlite://")) as s:
        with pytest.raises(ValueError):m.statement_unique_map(s,select(literal(1).label("id")).limit(0),"missing")
def test_existing_offset_and_range():
    with Session(create_engine("sqlite://")) as s:
        q=union_all(select(literal(1)),select(literal(2))).offset(1)
        assert m.statement_require_range(s,q,1,1)==1
        assert m.statement_at_most(s,q,1)
