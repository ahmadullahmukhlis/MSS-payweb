import pytest
from sqlalchemy import create_engine,select,literal,union_all
from pyweb import orm_query_aggregate_columns as m

def statement():
    return union_all(*(select(literal(g).label("group"),literal(v).label("value"),literal(w).label("weight")) for g,v,w in [("a",10,1),("a",20,3),("b",None,100),("b",40,0),("b",90,-1)]))

def test_weighted_average_excludes_null_and_negative_weights():
    with create_engine("sqlite://").connect() as c:
        assert float(c.scalar(m.aggregate_weighted_average(statement(),"value","weight")))==17.5

def test_zero_weight_returns_none():
    with create_engine("sqlite://").connect() as c:
        assert c.scalar(m.aggregate_weighted_average(select(literal(10).label("v"),literal(0).label("w")),"v","w")) is None

def test_aggregate_contract_errors():
    for fields in (None,{"bad":1},{"bad":([], "sum")},{"a"*64:("value","sum")}):
        with pytest.raises(ValueError):m.aggregate_columns(statement(),fields)

def test_authorized_aggregate_denial():
    with pytest.raises(PermissionError):m.aggregate_grouped_authorized(None,statement(),["group"],{"total":("value","sum")},actor=1,authorize=lambda a,k:k!="value")

def test_aggregate_snapshots_callback_mutation():
    fields={"total":("value","sum")}
    def auth(*a):fields.clear();return True
    with create_engine("sqlite://").connect() as c:
        result=m.aggregate_grouped_authorized(c,statement(),["group"],fields,actor=1,authorize=auth)
        assert {row["group"]:row["total"] for row in result}=={"a":30,"b":130}
