import pytest
from sqlalchemy import MetaData,Table,Column,Integer,ForeignKey
from pyweb import database_schema_table_dependency_order as m

def graph():
    md=MetaData()
    for name,parents in (("root",()),("left",("root",)),("right",("root",)),("leaf",("left","right")),("other",())):
        Table(name,md,Column("id",Integer,primary_key=True),*(Column("ref"+str(i),Integer,ForeignKey(p+".id")) for i,p in enumerate(parents)))
    return md

def test_migration_waves():
    md=graph()
    assert m.dependency_migration_waves(md,["left","right"])=={"apply":(("left","right"),("leaf",)),"rollback":(("leaf",),("left","right")),"prerequisites":("root",)}

def test_empty_and_multiple_roots():
    md=graph()
    assert m.dependency_migration_waves(md,[])=={"apply":(),"rollback":(),"prerequisites":()}
    assert m.dependency_affected(md,["root","left"])==("root","left","right","leaf")

def test_order_and_levels():
    md=graph()
    assert m.dependency_levels(md)=={"other":0,"root":0,"left":1,"right":1,"leaf":2}
    assert m.selected_order(md,["leaf"])==("root","left","right","leaf")

def test_path_budget_and_order():
    md=graph()
    assert m.dependency_paths(md,"root","leaf")==(("root","left","leaf"),("root","right","leaf"))
    with pytest.raises(ValueError):m.dependency_paths(md,"root","leaf",maximum=2)

def test_malformed_selections():
    md=graph()
    for value in (None,{"root":1},[[]]):
        with pytest.raises(ValueError):m.selected_order(md,value)
        with pytest.raises(ValueError):m.dependency_affected(md,value)
    assert not m.dependency_is_valid(md,[[]]*5)
