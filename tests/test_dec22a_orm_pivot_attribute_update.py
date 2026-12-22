import pytest
from sqlalchemy import create_engine,MetaData,Table,Column,Integer,String
from pyweb.orm_pivot_attribute_update import *
@pytest.fixture
def setup():
    engine=create_engine("sqlite://")
    table=Table("pivot",MetaData(),Column("parent",Integer,primary_key=True),Column("related",Integer,primary_key=True),Column("label",String))
    table.metadata.create_all(engine)
    with engine.begin() as c:
        c.execute(table.insert(),[{"parent":1,"related":2,"label":"old"},{"parent":2,"related":2,"label":"other"}])
    with engine.begin() as c:yield c,table
    engine.dispose()
def test_columns(setup):
    _,t=setup
    with pytest.raises(ValueError):pivot_columns(t,"parent","related",["parent"])
def test_plan(setup):
    _,t=setup
    with pytest.raises(ValueError):pivot_attribute_plan(t,"parent","related",[(2,{"label":"a"}),(2,{"label":"b"})],allowed=["label"])
def test_read(setup):
    c,t=setup;assert pivot_attribute_read(c,t,"parent","related",1,2,allowed=["label"])=={"label":"old"}
def test_required(setup):
    c,t=setup
    with pytest.raises(LookupError):pivot_attribute_required(c,t,"parent","related",1,99,{"label":"new"},allowed=["label"])
def test_batch(setup):
    c,t=setup
    with pytest.raises(LookupError):pivot_attribute_batch(c,t,"parent","related",1,[(2,{"label":"new"}),(99,{"label":"new"})],allowed=["label"])
    assert pivot_attribute_read(c,t,"parent","related",1,2,allowed=["label"])=={"label":"old"}
def test_authorized(setup):
    c,t=setup
    with pytest.raises(PermissionError):pivot_attribute_authorized(c,t,"parent","related",1,[(2,{"label":"x"})],allowed=["label"],actor=1,authorize=lambda *_:False)
def test_compare(setup):
    c,t=setup;assert not pivot_attribute_compare(c,t,"parent","related",1,2,{"label":"wrong"},{"label":"new"},allowed=["label"])
def test_diff():assert pivot_attribute_diff({"a":1},{"a":1,"b":2})=={"b":2}
def test_patch(setup):
    c,t=setup;assert pivot_attribute_patch(c,t,"parent","related",1,2,{"label":"new"},allowed=["label"])
    assert pivot_attribute_read(c,t,"parent","related",2,2,allowed=["label"])=={"label":"other"}
def test_summary(setup):
    _,t=setup;assert pivot_attribute_summary(t,"parent","related",[(2,{"label":"x"})],allowed=["label"])=={"rows":1,"fields":("label",)}
