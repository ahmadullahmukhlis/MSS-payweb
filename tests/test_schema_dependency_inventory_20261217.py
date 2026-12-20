import pytest
from pyweb import database_schema_table_dependency_order as m
from sqlalchemy import MetaData,Table,Column,Integer,ForeignKey
def metadata():
    md=MetaData()
    Table("parent",md,Column("id",Integer,primary_key=True))
    Table("child",md,Column("id",Integer,primary_key=True),Column("parent_id",Integer,ForeignKey("parent.id")))
    Table("other",md,Column("id",Integer,primary_key=True))
    return md

def test_dependency_edges():
    assert m.dependency_edges(metadata())==(("parent","child"),)

def test_direct_parents():
    assert m.direct_parents(metadata(),"child")==("parent",)

def test_direct_children():
    assert m.direct_children(metadata(),"parent")==("child",)

def test_root_tables():
    assert m.root_tables(metadata())==("other","parent")

def test_leaf_tables():
    assert m.leaf_tables(metadata())==("child","other")

def test_ancestor_tables():
    assert m.ancestor_tables(metadata(),"child")==("parent",)

def test_descendant_tables():
    assert m.descendant_tables(metadata(),"parent")==("child",)

def test_drop_order():
    order=m.drop_order(metadata());assert order.index("child")<order.index("parent")

def test_selected_order():
    assert m.selected_order(metadata(),["child"])==("parent","child")

def test_dependency_report():
    assert m.dependency_report(metadata())["edges"]==(("parent","child"),)
