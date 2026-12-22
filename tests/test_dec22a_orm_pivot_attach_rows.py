import pytest
from sqlalchemy import create_engine,MetaData,Table,Column,Integer,String
from pyweb.orm_pivot_attach_rows import *
@pytest.fixture
def db():
    e=create_engine("sqlite://");t=Table("pivot",MetaData(),Column("parent",Integer,primary_key=True),Column("child",Integer,primary_key=True),Column("label",String))
    t.metadata.create_all(e)
    with e.begin() as c:
        c.execute(t.insert().values(parent=1,child=2))
        yield c,t
    e.dispose()
def test_ids():
    with pytest.raises(ValueError):attachment_ids([1,1])
def test_columns(db):
    _,t=db
    with pytest.raises(ValueError):attachment_columns(t,"parent","child",["parent"])
def test_entries(db):
    _,t=db;assert attachment_entries(t,"parent","child",1,[(3,{"label":"x"})],allowed=["label"])[0]["label"]=="x"
def test_existing(db):
    c,t=db;assert attachment_existing(c,t,"parent","child",1,[2,3])=={2}
def test_plan(db):
    c,t=db;assert attachment_plan(c,t,"parent","child",1,[2,3])["missing"]==(3,)
def test_insert(db):
    c,t=db;assert attachment_insert(c,t,"parent","child",1,[(3,{})])==1
def test_authorized(db):
    c,t=db
    with pytest.raises(PermissionError):attachment_authorized(c,t,"parent","child",1,[(3,{})],actor=None,authorize=lambda *_:True)
def test_missing(db):
    c,t=db;assert attachment_missing(c,t,"parent","child",1,[2,3])==1
def test_absent(db):
    c,t=db
    with pytest.raises(ValueError):attachment_require_absent(c,t,"parent","child",1,[2])
def test_summary(db):
    _,t=db;assert attachment_summary(t,"parent","child",1,[(3,{"label":"x"})],allowed=["label"])["attributes"]==("label",)
