import pytest
from sqlalchemy import create_engine,select,literal,union_all
from pyweb.orm_query_aggregate_columns import aggregate_columns
def test_aggregates():
    q=union_all(select(literal(1).label("n")),select(literal(3).label("n")))
    with create_engine("sqlite://").connect() as c:
        r=c.execute(aggregate_columns(q,{"total":("n","sum"),"mean":("n","avg"),"count":("n","count")})).one()
        assert r.total==4
        assert r.mean==2
        assert r.count==2
    with pytest.raises(ValueError): aggregate_columns(q,{"bad":("n","raw")})
    with pytest.raises(ValueError): aggregate_columns(q,{})
