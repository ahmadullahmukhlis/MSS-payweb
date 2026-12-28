import os
import pytest
from sqlalchemy import Column, ForeignKey, Integer, Table, select, inspect
from sqlalchemy.orm import Mapped, mapped_column, relationship
from pyweb import Database,Model,SoftDeletes
from pyweb.relation_stats import RelationStat
from pyweb.pivot import attach,detach,sync


links=Table('orm_advanced_links',Model.metadata,
    Column('parent_id',ForeignKey('orm_advanced_parents.id'),primary_key=True),
    Column('tag_id',ForeignKey('orm_advanced_tags.id'),primary_key=True))


class Parent(Model):
    __tablename__='orm_advanced_parents'
    id:Mapped[int]=mapped_column(primary_key=True)
    children:Mapped[list['Child']]=relationship(lambda: Child,back_populates='parent')
    tags:Mapped[list['Tag']]=relationship(lambda: Tag,secondary=links,back_populates='parents')


class Child(SoftDeletes,Model):
    __tablename__='orm_advanced_children'
    id:Mapped[int]=mapped_column(primary_key=True)
    parent_id:Mapped[int]=mapped_column(ForeignKey('orm_advanced_parents.id'))
    amount:Mapped[int]
    parent:Mapped[Parent]=relationship(back_populates='children')
    leaves:Mapped[list['Leaf']]=relationship(lambda: Leaf,back_populates='child')


class Leaf(SoftDeletes,Model):
    __tablename__='orm_advanced_leaves'
    id:Mapped[int]=mapped_column(primary_key=True)
    child_id:Mapped[int]=mapped_column(ForeignKey('orm_advanced_children.id'))
    score:Mapped[int]
    child:Mapped[Child]=relationship(back_populates='leaves')


class Tag(SoftDeletes,Model):
    __tablename__='orm_advanced_tags'
    id:Mapped[int]=mapped_column(primary_key=True)
    parents:Mapped[list[Parent]]=relationship(secondary=links,back_populates='tags')


@pytest.fixture
def db(tmp_path):
    url=os.getenv('PYWEB_ORM_TEST_DATABASE_URL')
    db=Database(url or 'sqlite:///'+str(tmp_path/'orm.db'))
    if url and inspect(db.engine).get_table_names():
        db.engine.dispose();raise RuntimeError('ORM test database must be empty')
    tables=[Parent.__table__,Child.__table__,Leaf.__table__,Tag.__table__,links]
    Model.metadata.create_all(db.engine,tables=tables)
    with db.transaction() as s:
        for i in range(1,4):Parent.create(s,id=i);Tag.create(s,id=i)
        for i,parent,amount in ((1,1,10),(2,1,30),(3,2,50)):Child.create(s,id=i,parent_id=parent,amount=amount)
        Child.find(s,3).delete(s)
        Leaf.create(s,id=1,child_id=1,score=9)
        Leaf.create(s,id=2,child_id=2,score=10).delete(s)
        Leaf.create(s,id=3,child_id=3,score=11)
    try:yield db
    finally:
        Model.metadata.drop_all(db.engine,tables=tables)
        db.engine.dispose()


def ids(rows):return [r.id for r in rows]


def test_nested_has_missing_and_soft_deletes(db):
    with db.transaction() as s:
        q=Parent.query(s).order_by('id')
        assert ids(q.where_has('children.leaves',Leaf.score>=9).get())==[1]
        assert ids(q.where_doesnt_have('children.leaves',Leaf.score>=9).get())==[2,3]
        assert ids(q.where_has('children.leaves',Leaf.score>=10,include_deleted=True).get())==[1,2]
        assert ids(q.where_has('children.parent').get())==[1]
        for path in ('children.unknown','children..leaves','.children','children.'*9):
            with pytest.raises(ValueError):q.where_has(path)


def test_nested_eager_load(db):
    with db.transaction() as s:
        rows=Parent.query(s).order_by('id').with_scoped_related('children.leaves',Leaf.score>=9).get()
        assert [sorted(ids(p.children)) for p in rows]==[[1,2],[],[]]
        assert [sorted(ids(c.leaves)) for c in sorted(rows[0].children,key=lambda c:c.id)]==[[1],[]]


def test_aggregates_and_count_filter(db):
    with db.transaction() as s:
        q=Parent.query(s).order_by('id')
        result=q.relation_stats(n=RelationStat('children'),total=RelationStat('children','sum','amount'),average=RelationStat('children','avg','amount'),low=RelationStat('children','min','amount'),high=RelationStat('children','max','amount'))
        assert result[0][1]=={'n':2,'total':40,'average':20,'low':10,'high':30}
        assert result[1][1]==result[2][1]=={'n':0,'total':None,'average':None,'low':None,'high':None}
        assert ids(q.where_related_count('children','>=',2).get())==[1]
        assert ids(q.where_related_count('children','=',0).get())==[2,3]
        assert ids(q.where_related_count('children','=',1,predicate=lambda child:child.amount>=20).get())==[1]
        assert ids(q.where_related_count('children','>=',1,include_deleted=True).get())==[1,2]
        assert q.limit(1).relation_stats(n=RelationStat('children'))[0][1]=={'n':2}
        assert Child.query(s).order_by('id').relation_stats(n=RelationStat('parent'))[0][1]=={'n':1}
        with pytest.raises(ValueError):q.relation_stats(n=RelationStat('children','sum','leaves'))
        with pytest.raises(ValueError):q.where_related_count('children','bad',1)
        with pytest.raises(TypeError):q.relation_stats(n=RelationStat('children',predicate=lambda child:True))


def test_pivot_attach_detach_sync_and_stats(db):
    with db.transaction() as s:
        parent=Parent.find(s,1);tags=Tag.query(s).order_by('id').get()
        assert attach(s,parent,'tags',*tags[:2])=={'attached':2,'detached':0}
        assert attach(s,parent,'tags',tags[0])=={'attached':0,'detached':0}
        assert sorted(ids(parent.tags))==[1,2]
        assert ids(tags[0].parents)==[1]
        assert detach(s,parent,'tags',tags[0])=={'attached':0,'detached':1}
        assert tags[0].parents==[]
        assert sync(s,parent,'tags',[tags[0],tags[2]])=={'attached':2,'detached':1}
        assert sorted(ids(parent.tags))==[1,3]
        tags[2].delete(s)
        assert Parent.query(s).where('id',1).relation_stats(n=RelationStat('tags'))[0][1]=={'n':1}
        assert Parent.query(s).where('id',1).relation_stats(n=RelationStat('tags',include_deleted=True))[0][1]=={'n':2}
        with pytest.raises(ValueError):attach(s,parent,'tags',tags[2])
        assert detach(s,parent,'tags',tags[2])=={'attached':0,'detached':1}
        assert sync(s,parent,'tags',[])=={'attached':0,'detached':1}
        with pytest.raises(ValueError):attach(s,parent,'children',Child.find(s,1))
        with pytest.raises(ValueError):attach(s,parent,'tags',Tag(id=5))


def test_pivot_rollback_and_session_boundary(db):
    with pytest.raises(RuntimeError),db.transaction() as s:
        attach(s,Parent.find(s,1),'tags',Tag.find(s,1));raise RuntimeError('rollback')
    with db.transaction() as s, db.transaction() as other:
        parent=Parent.find(s,1)
        assert parent.tags==[]
        with pytest.raises(ValueError):attach(s,parent,'tags',Tag.find(other,1))


def test_pivot_limit_and_aggregate_dialects(db):
    from sqlalchemy.dialects import postgresql,mysql
    with db.transaction() as s:
        parent=Parent.find(s,1);tag=Tag.find(s,1)
        with pytest.raises(ValueError):sync(s,parent,'tags',[tag]*501)
        assert parent.tags==[]
        stmt=select(Parent.id,RelationStat('tags',predicate=lambda t:t.id>0).expression(Parent))
        for dialect in (postgresql.dialect(),mysql.dialect()):
            compiled=str(stmt.compile(dialect=dialect))
            assert 'count(*)' in compiled and 'orm_advanced_links' in compiled and 'deleted_at IS NULL' in compiled


def test_relationship_targets_are_module_local():
    from sqlalchemy import inspect
    assert inspect(Parent).relationships["children"].mapper.class_ is Child
    assert inspect(Parent).relationships["tags"].mapper.class_ is Tag
    assert inspect(Child).relationships["leaves"].mapper.class_ is Leaf
