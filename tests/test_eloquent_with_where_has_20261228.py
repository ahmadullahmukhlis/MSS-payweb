import pytest
from sqlalchemy import ForeignKey,String
from sqlalchemy.orm import Mapped,mapped_column,relationship
from pyweb.database import Database,Model,SoftDeletes
from pyweb.eloquent import Eloquent,EloquentModel

class Parent(EloquentModel):
    __tablename__="with_where_has_parent"
    __fillable__=("name",)
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]=mapped_column(String(50))
    children:Mapped[list["Child"]]=relationship(lambda: Child,back_populates="parent")
class Child(EloquentModel,SoftDeletes):
    __tablename__="with_where_has_child"
    __fillable__=("parent_id","tenant","score")
    __query_scopes__=(lambda model,session:model.tenant==session.info["tenant"],)
    id:Mapped[int]=mapped_column(primary_key=True)
    parent_id:Mapped[int]=mapped_column(ForeignKey("with_where_has_parent.id"))
    tenant:Mapped[int]
    score:Mapped[int]
    parent:Mapped[Parent]=relationship(back_populates="children")
    notes:Mapped[list["Note"]]=relationship(lambda: Note,back_populates="child")
class Note(EloquentModel):
    __tablename__="with_where_has_note"
    __fillable__=("child_id","text")
    id:Mapped[int]=mapped_column(primary_key=True)
    child_id:Mapped[int]=mapped_column(ForeignKey("with_where_has_child.id"))
    text:Mapped[str]=mapped_column(String(50))
    child:Mapped[Child]=relationship(back_populates="notes")
@pytest.fixture
def session():
    db=Database("sqlite://")
    Model.metadata.create_all(db.engine,tables=[Parent.__table__,Child.__table__,Note.__table__])
    with Eloquent.transaction(db) as s:
        s.info["tenant"]=1
        p=Parent.create(name="yes");q=Parent.create(name="other")
        c=Child.create(parent_id=p.id,tenant=1,score=10)
        Child.create(parent_id=p.id,tenant=1,score=1)
        Child.create(parent_id=p.id,tenant=2,score=20)
        Child.create(parent_id=q.id,tenant=2,score=20)
        Child.create(parent_id=q.id,tenant=1,score=30).delete()
        Note.create(child_id=c.id,text="match")
        Note.create(child_id=c.id,text="other")
        s.expire_all()
        yield s
    db.dispose()
def test_filter_and_eager_load_match(session):
    rows=Parent.with_where_has("children",Child.score>=10).get()
    assert [p.name for p in rows]==["yes"]
    assert [c.score for c in rows[0].children]==[10]
def test_global_scope_excludes_other_tenant(session):
    assert Parent.with_where_has("children",Child.score==20).get()==[]
def test_include_deleted_explicit(session):
    assert Parent.with_where_has("children",Child.score==30).get()==[]
    rows=Parent.with_where_has("children",Child.score==30,include_deleted=True).get()
    assert [p.name for p in rows]==["other"]
def test_loaded_collection_replaced(session):
    p=Parent.where("name","yes").first()
    assert len(p.children)==3
    assert Parent.with_where_has("children",Child.score>=10).first() is p
    assert [c.score for c in p.children]==[10]
def test_nested_path_and_invalid_selection(session):
    p=Parent.with_where_has("children.notes",Note.text=="match").first()
    assert [n.text for c in p.children for n in c.notes]==["match"]
    with pytest.raises(ValueError):Parent.with_where_has("children.missing")


def test_relationship_targets_are_local():
    from sqlalchemy import inspect
    assert inspect(Parent).relationships['children'].mapper.class_ is Child
    assert inspect(Child).relationships['notes'].mapper.class_ is Note
