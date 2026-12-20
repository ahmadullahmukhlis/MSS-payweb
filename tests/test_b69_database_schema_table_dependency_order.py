import pytest
from sqlalchemy import MetaData,Table,Column,Integer,ForeignKey
from pyweb.database_schema_table_dependency_order import dependency_plan
def graph(deferred=False):
    m=MetaData()
    Table("parent",m,Column("id",Integer,primary_key=True))
    Table("child",m,Column("id",Integer,primary_key=True),Column("parent_id",Integer,ForeignKey("parent.id",use_alter=deferred)))
    return m
def test_create(): assert dependency_plan(graph())["create"]==["parent","child"]
def test_drop(): assert dependency_plan(graph())["drop"]==["child","parent"]
def test_dependencies(): assert dependency_plan(graph())["dependencies"]=={"child":["parent"],"parent":[]}
def test_deferred(): assert dependency_plan(graph(True))["deferred"]==[("child","parent_id","parent")]
def test_deferred_excluded(): assert dependency_plan(graph(True))["dependencies"]["child"]==[]
def test_empty(): assert dependency_plan(MetaData())=={"create":[],"drop":[],"dependencies":{},"deferred":[]}
def test_self():
    m=MetaData()
    Table("node",m,Column("id",Integer,primary_key=True),Column("parent",Integer,ForeignKey("node.id")))
    assert dependency_plan(m)["dependencies"]=={"node":[]}
def test_table_budget():
    with pytest.raises(ValueError):dependency_plan(graph(),maximum=1)
def test_edge_budget():
    m=graph()
    Table("another",m,Column("id",Integer,ForeignKey("parent.id")))
    with pytest.raises(ValueError):dependency_plan(m,max_edges=1)
def test_invalid_budget():
    with pytest.raises(ValueError):dependency_plan(graph(),maximum=True)
