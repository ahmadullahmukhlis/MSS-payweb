import pytest
from sqlalchemy import create_engine,MetaData,Table,Column,Integer
from pyweb.orm_pivot_detach_rows import *
@pytest.fixture
def db():
    e=create_engine("sqlite://");t=Table("pivot",MetaData(),Column("parent",Integer,primary_key=True),Column("child",Integer,primary_key=True))
    t.metadata.create_all(e)
    with e.begin() as c:
        c.execute(t.insert(),[{"parent":1,"child":2},{"parent":2,"child":2}]);yield c,t
    e.dispose()
def test_selection():
    with pytest.raises(ValueError):detachment_selection([1,1])
def test_columns(db):
    c,t=db
    with pytest.raises(ValueError):detachment_columns(t,"parent","parent",1)
def test_plan(db):
    c,t=db;assert detachment_plan(c,t,"parent","child",1,[2,3])=={"present":(2,),"missing":(3,)}
def test_require():
    with pytest.raises(LookupError):detachment_require_present({"present":(),"missing":(1,)})
def test_atomic(db):
    c,t=db
    with pytest.raises(LookupError):detachment_atomic(c,t,"parent","child",1,[2,3])
    assert detachment_remaining(c,t,"parent","child",1)==(2,)
def test_auth():
    with pytest.raises(PermissionError):detachment_authorize(1,[2],actor=1,authorize=lambda *_:False)
def test_authorized(db):
    c,t=db;assert detachment_authorized(c,t,"parent","child",1,[2],actor=1,authorize=lambda *_:True)==1
    assert detachment_remaining(c,t,"parent","child",2)==(2,)
def test_report():assert detachment_report({"present":(1,),"missing":()})["complete"]
def test_remaining(db):
    c,t=db;assert detachment_remaining(c,t,"parent","child",1)==(2,)
def test_all(db):
    c,t=db
    with pytest.raises(PermissionError):detachment_all(c,t,"parent","child",1,actor=1,authorize=lambda *_:True)
    assert detachment_all(c,t,"parent","child",1,actor=1,authorize=lambda *_:True,confirmed=True)==1
