import pytest
from sqlalchemy import create_engine,ForeignKey,event
from sqlalchemy.orm import Session,Mapped,mapped_column,relationship
from pyweb.database import Model
from pyweb.model_serialization import resource_collection,resource_selection
class Parent(Model):
    __tablename__="resource_budget_parent"
    id:Mapped[int]=mapped_column(primary_key=True)
    children:Mapped[list["Child"]]=relationship(lambda: Child)
class Child(Model):
    __tablename__="resource_budget_child"
    id:Mapped[int]=mapped_column(primary_key=True)
    parent_id:Mapped[int]=mapped_column(ForeignKey("resource_budget_parent.id"))
def test_empty_result_projection_checked_without_sql():
    engine=create_engine("sqlite://")
    seen=[]
    event.listen(engine,"before_cursor_execute",lambda *a:seen.append(1))
    with Session(engine) as s:
        for fn in (Parent.query(s).resource_rows,Parent.query(s).resource_page):
            with pytest.raises(ValueError):fn(fields=["missing"])
    assert seen==[]
    engine.dispose()
def test_nested_selection_preflight():
    with pytest.raises(ValueError):resource_selection(Parent,["id"],{"children":{"fields":["missing"]}})
def test_shared_graph_budget():
    rows=[Parent(id=1,children=[Child(id=1,parent_id=1)]),Parent(id=2,children=[Child(id=2,parent_id=2)])]
    spec={"children":{"fields":["id"]}}
    with pytest.raises(ValueError):resource_collection(rows,model=Parent,fields=["id"],relations=spec,maximum_nodes=3)
    assert len(resource_collection(rows,model=Parent,fields=["id"],relations=spec,maximum_nodes=4))==2
def test_selection_snapshot():
    fields=["id"];related={"children":{"fields":["id"]}}
    f,r=resource_selection(Parent,fields,related)
    fields.clear();related["children"]["fields"].clear()
    assert f==("id",) and r["children"]["fields"]==("id",)
def test_query_collection_and_page():
    e=create_engine("sqlite://")
    Model.metadata.create_all(e,tables=[Parent.__table__,Child.__table__])
    with Session(e) as s,s.begin():
        s.add_all([Parent(id=1,children=[Child(id=1,parent_id=1)]),Parent(id=2,children=[])])
        s.flush()
        q=Parent.query(s).with_related("children").order_by("id")
        spec={"children":{"fields":["id"]}}
        expected=[{"id":1,"children":[{"id":1}]},{"id":2,"children":[]}]
        assert q.resource_rows(fields=["id"],relations=spec)==expected
        assert q.resource_page(1,2,fields=["id"],relations=spec)["data"]==expected
    e.dispose()


def test_resource_relationship_target_is_local():
    from sqlalchemy import inspect
    assert inspect(Parent).relationships['children'].mapper.class_ is Child
