import pytest
from sqlalchemy import select,literal
from pyweb.database import Database
from pyweb import database_readonly_query_service as r
@pytest.fixture
def db():
    d=Database("sqlite://");yield d;d.dispose()
S=select(literal(1).label("id"),literal("a").label("name"))
def test_statement(): assert r.report_statement(S.limit(0),limit=10)._limit_clause.value==0
def test_bounded(db): assert r.read_bounded_report(db,S.limit(0))==[]
def test_first(db): assert r.read_report_first(db,S)=={"id":1,"name":"a"}
def test_sole(db):
    with pytest.raises(LookupError): r.read_report_sole(db,S.limit(0))
def test_columns(db): assert r.read_report_columns(db,S,["name"])==[{"name":"a"}]
def test_scalar(db): assert r.read_report_scalar(db,select(literal(1).label("x")))==1
def test_exists(db): assert not r.read_report_exists(db,S.limit(0))
def test_map(db): assert r.read_report_map(db,S,"id","name")=={1:"a"}
def test_transform(db): assert r.read_report_transform(db,S,lambda row:row["name"])==["a"]
def test_summary(db): assert r.read_report_summary(db,S)["count"]==1
