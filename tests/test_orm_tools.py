import os
import pytest
from sqlalchemy import Column, ForeignKey, Integer, String, Table, select, text, inspect
from sqlalchemy.orm import Mapped, mapped_column, relationship
from pyweb import Database, Model, SoftDeletes
from pyweb.orm_tools import MorphMap, ReadRouting, QueryMonitor, savepoint, upsert
from pyweb.pivot import set_attributes
from pyweb.relation_stats import RelationStat


class Item(SoftDeletes, Model):
    __tablename__='orm_tools_items'
    id:Mapped[int]=mapped_column(primary_key=True)
    tenant:Mapped[int]
    amount:Mapped[int]
    __query_scopes__=(lambda model,session:model.tenant==session.info['tenant'],)
    @classmethod
    def scope_paid(cls,q,minimum):return q.filter(cls.amount>=minimum)
    @classmethod
    async def scope_async(cls,q):return q


class Note(Model):
    __tablename__='orm_tools_notes'
    id:Mapped[int]=mapped_column(primary_key=True)
    kind:Mapped[str]=mapped_column(String(32))
    target_id:Mapped[int]


roles=Table('orm_tools_roles',Model.metadata,
    Column('account_id',ForeignKey('orm_tools_accounts.id'),primary_key=True),
    Column('role_id',ForeignKey('orm_tools_groups.id'),primary_key=True),
    Column('level',Integer,nullable=False))


class Account(Model):
    __tablename__='orm_tools_accounts'
    id:Mapped[int]=mapped_column(primary_key=True)
    groups:Mapped[list['Group']]=relationship(lambda: Group,secondary=roles)


class Group(Model):
    __tablename__='orm_tools_groups'
    id:Mapped[int]=mapped_column(primary_key=True)


TABLES=[Item.__table__,Note.__table__,Account.__table__,Group.__table__,roles]


def init(db):
    Model.metadata.create_all(db.engine,tables=TABLES)
    with db.transaction() as s:
        for i,tenant,amount in ((1,1,10),(2,1,20),(3,2,30),(4,1,40),(5,1,50)):
            Item.create(s,id=i,tenant=tenant,amount=amount)
        s.info['tenant']=1;Item.find(s,4).delete(s)
        Note.create(s,id=1,kind='unknown',target_id=0)
        Account.create(s,id=1);Group.create(s,id=1);Group.create(s,id=2)


@pytest.fixture
def db(tmp_path):
    url=os.getenv('PYWEB_ORM_TEST_DATABASE_URL')
    db=Database(url or 'sqlite:///'+str(tmp_path/'orm.db'))
    if url and inspect(db.engine).get_table_names():
        db.engine.dispose();raise RuntimeError('ORM test database must be empty')
    try:init(db);yield db
    finally:Model.metadata.drop_all(db.engine,tables=TABLES);db.engine.dispose()


def test_global_and_local_scopes(db):
    with db.transaction() as s:
        q=Item.query(s)
        with pytest.raises(KeyError):q.get()
        s.info['tenant']=1
        assert q.order_by('id').pluck('id')==[1,2,5]
        assert q.count()==3 and q.with_trashed().count()==4
        assert Item.find(s,3) is None
        assert q.scope('paid',20).order_by('id').pluck('id')==[2,5]
        with pytest.raises(ValueError):q.scope('missing')
        with pytest.raises(TypeError):q.scope('async')
        s.info['tenant']=2;assert q.pluck('id')==[3]


def test_morph_association_and_policy(db):
    morph=MorphMap({'item':Item,'group':Group})
    with db.transaction() as s:
        s.info['tenant']=1;note=Note.find(s,1);item=Item.find(s,2)
        kw=dict(type_field='kind',id_field='target_id',authorize=lambda a,b:True)
        assert morph.resolve(s,note,**kw) is None
        morph.associate(s,note,item,**kw)
        assert (note.kind,note.target_id)==('item',2)
        assert morph.resolve(s,note,**kw) is item
        assert morph.resolve(s,note,**{**kw,'authorize':lambda a,b:False}) is None
        with pytest.raises(PermissionError):morph.associate(s,note,Group.find(s,1),**{**kw,'authorize':lambda a,b:1})
        s.info['tenant']=2;assert morph.resolve(s,note,**kw) is None
        morph.associate(s,note,Group.find(s,1),**kw)
        assert isinstance(morph.resolve(s,note,**kw),Group)


def test_pivot_attributes_and_existence(db):
    with db.transaction() as s:
        a=Account.find(s,1);g=Group.find(s,1)
        assert set_attributes(s,a,'groups',g,{'level':1},allowed=('level',)) is True
        assert set_attributes(s,a,'groups',g,{'level':3},allowed=('level',)) is False
        assert s.scalar(select(roles.c.level))==3
        assert [x.id for x in a.groups]==[1]
        assert Account.query(s).relation_stats(has_group=RelationStat('groups','exists'))[0][1]=={'has_group':True}
        assert Account.query(s).relation_stats(has_group=RelationStat('groups','exists',predicate=lambda g:g.id==2))[0][1]=={'has_group':False}
        with pytest.raises(ValueError):set_attributes(s,a,'groups',g,{'role_id':2},allowed=('role_id',))
    with pytest.raises(RuntimeError),db.transaction() as s:
        set_attributes(s,Account.find(s,1),'groups',Group.find(s,1),{'level':9},allowed=('level',));raise RuntimeError('rollback')
    with db.transaction() as s:assert s.scalar(select(roles.c.level))==3


def test_savepoints_and_outer_rollback(db):
    with db.transaction() as s:
        with pytest.raises(RuntimeError),savepoint(s):
            Group.create(s,id=8);raise RuntimeError('inner')
        Group.create(s,id=9)
    with db.transaction() as s:assert Group.find(s,8) is None and Group.find(s,9) is not None
    with pytest.raises(RuntimeError),db.transaction() as s:
        with savepoint(s):Group.create(s,id=10)
        raise RuntimeError('outer')
    with db.transaction() as s:assert Group.find(s,10) is None


def test_native_upsert_and_rollback(db):
    with db.transaction() as s:
        s.info['tenant']=1;existing=Item.find(s,1)
        assert upsert(s,Item,[{'id':1,'tenant':1,'amount':99},{'id':6,'tenant':1,'amount':60}],update_fields=('amount',))==2
        assert existing.amount==99 and Item.find(s,6).amount==60
        with pytest.raises(ValueError):upsert(s,Item,[{'id':1,'amount':0}],update_fields=('id',))
        with pytest.raises(ValueError):upsert(s,Item,[{'id':1,'amount':0}]*2,update_fields=('amount',))
    with pytest.raises(RuntimeError),db.transaction() as s:
        upsert(s,Item,[{'id':1,'tenant':1,'amount':0}],update_fields=('amount',));raise RuntimeError('rollback')
    with db.transaction() as s:s.info['tenant']=1;assert Item.find(s,1).amount==99


def test_chunks_lazy_and_advanced_queries(db):
    with db.transaction() as s:
        s.info['tenant']=1;q=Item.query(s).order_by('amount',descending=True)
        assert [[r.id for r in page] for page in q.chunks(2)]==[[1,2],[5]]
        assert [r.id for r in q.lazy(1)]==[1,2,5]
        assert q.where_any(Item.amount==10,Item.amount==50).pluck('id')==[5,1]
        with pytest.raises(ValueError):q.where_any()
        with pytest.raises(ValueError):list(q.limit(1).chunks())
        with pytest.raises(ValueError):list(q.chunks(0))
        with pytest.raises(ValueError):q.pluck('unknown')


def test_explicit_read_routing(tmp_path):
    primary=Database('sqlite:///'+str(tmp_path/'primary.db'));replica=Database('sqlite:///'+str(tmp_path/'replica.db'))
    try:
        init(primary);init(replica)
        routing=ReadRouting(primary,[replica])
        with routing.write() as s:Group.create(s,id=9)
        with routing.read() as s:
            assert Group.find(s,9) is None
            with pytest.raises(RuntimeError):s.execute(Group.__table__.delete())
            with pytest.raises(RuntimeError):Group.create(s,id=8)
        with routing.read(consistent=True) as s:assert Group.find(s,9) is not None
        with pytest.raises(ValueError):
            with routing.read(replica=1):pass
        with routing.read() as s:assert Group.find(s,8) is None
    finally:primary.engine.dispose();replica.engine.dispose()


def test_query_monitor_isolation_and_errors(db):
    monitor=QueryMonitor(db,slow_ms=0)
    try:
        with monitor.capture() as a:
            with db.transaction() as s:s.execute(text('SELECT 1'))
            with monitor.capture() as b:
                with db.transaction() as s:s.execute(text('SELECT 2'))
            with pytest.raises(Exception),db.transaction() as s:s.execute(text('SELECT * FROM invalid_table_xyz'))
        assert (a.count,a.failed,a.slow)==(2,1,2) and a.total_ms>=0
        assert (b.count,b.failed)==(1,0)
        with db.transaction() as s:s.execute(text('SELECT 3'))
        assert a.count==2
    finally:monitor.close()
