import pytest
from sqlalchemy import create_engine,Table,Column,Integer,MetaData,select
from pyweb import orm_query_null_policy as m

@pytest.fixture
def data():
    engine=create_engine("sqlite://");meta=MetaData()
    table=Table("items",meta,Column("id",Integer,primary_key=True),Column("a",Integer),Column("b",Integer))
    meta.create_all(engine)
    with engine.begin() as conn:
        conn.execute(table.insert(),[{"id":1,"a":None,"b":None},{"id":2,"a":1,"b":None},{"id":3,"a":2,"b":3}])
        yield conn,table
    engine.dispose()

def test_coverage_window(data):
    s,t=data
    assert m.null_field_coverage(s,select(t).order_by(t.c.id).limit(2),t.c,["a","b"])=={"a":{"total":2,"present":1,"missing":1},"b":{"total":2,"present":0,"missing":2}}

def test_required_missing_budget(data):
    s,t=data
    with pytest.raises(ValueError):m.null_required_fields(s,select(t),t.c,["a"])
    assert m.null_required_fields(s,select(t),t.c,["a"],maximum_missing=1)["a"]["missing"]==1

def test_authorization_snapshot(data):
    s,t=data;fields=["a"]
    def auth(actor,field):fields.append("b");return True
    assert tuple(m.null_authorized_coverage(s,select(t),t.c,fields,actor=1,authorize=auth))==("a",)
    with pytest.raises(PermissionError):m.null_authorized_coverage(s,select(t),t.c,["a"],actor=1,authorize=lambda *_:False)

def test_pair_counts_and_empty_scope(data):
    s,t=data
    assert m.null_missing_pairs(s,select(t),t.c,["a","b"])=={("a","b"):1}
    assert m.null_missing_pairs(s,select(t).where(t.c.id==99),t.c,["a","b"])=={("a","b"):0}

def test_coverage_diff_validation(data):
    s,t=data
    a=m.null_field_coverage(s,select(t),t.c,["a"])
    b=m.null_field_coverage(s,select(t).where(t.c.id>1),t.c,["a"])
    assert m.null_coverage_diff(a,b)=={"a":-1}
    with pytest.raises(ValueError):m.null_coverage_diff(a,{"a":{"total":1,"present":1,"missing":1}})
