import pytest
from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped,mapped_column,relationship
from pyweb import Database,Model,SoftDeletes


class RelationshipParent(Model):
    __tablename__='test_relationship_parents'
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]
    children:Mapped[list['RelationshipChild']]=relationship(back_populates='parent')


class RelationshipChild(SoftDeletes,Model):
    __tablename__='test_relationship_children'
    id:Mapped[int]=mapped_column(primary_key=True)
    parent_id:Mapped[int]=mapped_column(ForeignKey('test_relationship_parents.id'))
    amount:Mapped[int]
    parent:Mapped[RelationshipParent]=relationship(back_populates='children')


@pytest.fixture
def db(tmp_path):
    database=Database('sqlite:///'+str(tmp_path/'relations.db'))
    RelationshipParent.__table__.create(database.engine)
    RelationshipChild.__table__.create(database.engine)
    with database.transaction() as s:
        for i in range(1,4):RelationshipParent.create(s,id=i,name=str(i))
        RelationshipChild.create(s,id=1,parent_id=1,amount=10)
        RelationshipChild.create(s,id=2,parent_id=1,amount=20)
        RelationshipChild.create(s,id=3,parent_id=2,amount=30).delete(s)
    yield database
    database.engine.dispose()


def ids(rows):return [row.id for row in rows]


def test_has_and_missing_relationships(db):
    with db.transaction() as s:
        q=RelationshipParent.query(s).order_by('id')
        assert ids(q.where_has('children').get())==[1]
        assert ids(q.where_doesnt_have('children').get())==[2,3]
        assert ids(q.where_has('children',include_deleted=True).get())==[1,2]
        assert ids(q.where_has('children',RelationshipChild.amount>15).get())==[1]
        assert ids(q.get())==[1,2,3]


def test_scalar_relationship_and_filters(db):
    with db.transaction() as s:
        q=RelationshipChild.query(s).order_by('id')
        assert ids(q.where_has('parent',RelationshipParent.name=='1').get())==[1,2]
        assert ids(q.where_between('amount',11,30).where_not_null('amount').get())==[2]


def test_scoped_eager_loading(db):
    with db.transaction() as s:
        parents=RelationshipParent.query(s).order_by('id').with_scoped_related('children',RelationshipChild.amount>=20).get()
        assert [ids(row.children) for row in parents]==[[2],[],[]]
    with db.transaction() as s:
        parents=RelationshipParent.query(s).order_by('id').with_scoped_related('children',include_deleted=True).get()
        assert [ids(row.children) for row in parents]==[[1,2],[3],[]]


def test_invalid_relationship(db):
    with db.transaction() as s:
        q=RelationshipParent.query(s)
        with pytest.raises(ValueError):q.where_has('name')
        with pytest.raises(ValueError):q.with_scoped_related('unknown')
        with pytest.raises(ValueError):q.where_between('children',1,2)
        with pytest.raises(TypeError):q.where_has('children',include_deleted=1)
