import os
import pytest
from sqlalchemy import Column,Integer,String,inspect,select,text
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.eloquent import Eloquent,EloquentModel
from pyweb.advanced import Factory
from pyweb.database_seed_plan import SeedPlan,Seeder
from pyweb.model_tools import observe
from pyweb.migrations import Migrator

class AcceptanceLifecycle(EloquentModel):
    __tablename__="acceptance_lifecycle_v2"
    __fillable__=("tenant","score","name")
    __hidden__=("private",)
    __casts__={"score":int}
    __query_scopes__=(lambda model,session:model.tenant==session.info["tenant"],)
    id:Mapped[int]=mapped_column(primary_key=True)
    tenant:Mapped[int]
    score:Mapped[int]
    name:Mapped[str]=mapped_column(String(80))
    private:Mapped[str]=mapped_column(String(80),default="internal")

@pytest.fixture
def db():
    db=Database(os.environ.get("MSS_ORM_TEST_DATABASE","sqlite:///:memory:"))
    table=AcceptanceLifecycle.__table__
    table.drop(db.engine,checkfirst=True);table.create(db.engine)
    try:yield db
    finally:table.drop(db.engine,checkfirst=True);db.dispose()

def test_cast_scope_and_resource_pagination(db):
    with Eloquent.transaction(db) as s:
        s.info["tenant"]=1
        record=AcceptanceLifecycle.create_casted(tenant=1,score="10",name="allowed")
        AcceptanceLifecycle.create(tenant=2,score=20,name="other")
        assert type(record.score) is int
        page=AcceptanceLifecycle.query(s).resource_page(1,1,fields=["id","score","private"])
        assert page["total"]==1 and page["data"]==[{"id":record.id,"score":10}]

def test_observer_lifecycle_and_removal(db):
    seen=[]
    class Observer:
        def after_insert(self,target,connection):seen.append("insert")
        def after_update(self,target,connection):seen.append("update")
        def after_delete(self,target,connection):seen.append("delete")
    remove=observe(AcceptanceLifecycle,Observer())
    try:
        with Eloquent.transaction(db) as s:
            s.info["tenant"]=1
            row=AcceptanceLifecycle.create(tenant=1,score=10,name="record")
            row.update({"score":20});row.delete()
        assert seen==["insert","update","delete"]
    finally:remove()
    with Eloquent.transaction(db) as s:
        s.info["tenant"]=1
        AcceptanceLifecycle.create(tenant=1,score=30,name="unobserved")
    assert seen==["insert","update","delete"]

def test_factory_and_seed_plan_dependency_rollback(db):
    factory=Factory(AcceptanceLifecycle,lambda:{"tenant":1,"score":0,"name":"default"})
    def parent(s,rng):factory.create(s,name="parent");return 1
    def child(s,rng):factory.create(s,name="child",score=rng.randrange(100));return 1
    plan=SeedPlan([Seeder("child",child,("parent",)),Seeder("parent",parent)])
    auth={"actor":1,"authorize":lambda *_:True}
    with pytest.raises(ValueError):plan.run(db,max_records=1,**auth)
    with db.transaction() as s:assert s.scalars(select(AcceptanceLifecycle.id)).all()==[]
    assert plan.run(db,**auth)["order"]==("parent","child")
    with db.transaction() as s:assert s.scalars(select(AcceptanceLifecycle.name).order_by(AcceptanceLifecycle.id)).all()==["parent","child"]

def test_nested_transaction_rollback(db):
    from pyweb.orm_tools import savepoint
    factory=Factory(AcceptanceLifecycle,lambda:{"tenant":1,"score":0,"name":"default"})
    with db.transaction() as s:
        factory.create(s,name="kept")
        with pytest.raises(RuntimeError):
            with savepoint(s):factory.create(s,name="discarded");raise RuntimeError("rollback")
        assert s.scalars(select(AcceptanceLifecycle.name)).all()==["kept"]

def test_migration_roundtrip_on_engine(db,tmp_path):
    # Dedicated acceptance database only. Do not touch unrelated ledger entries.
    migrator=Migrator(db,tmp_path)
    with db.engine.begin() as c:
        assert not inspect(c).has_table("pyweb_migrations"),"Acceptance database must have no application migration ledger"
    (tmp_path/"001_acceptance.py").write_text("""from sqlalchemy import Column,Integer
def upgrade(op):op.create_table("acceptance_schema_v2",Column("id",Integer,primary_key=True))
def downgrade(op):op.drop_table("acceptance_schema_v2")
""")
    try:
        assert migrator.upgrade()==["001_acceptance.py"]
        assert inspect(db.engine).has_table("acceptance_schema_v2")
        assert migrator.rollback_steps()==["001_acceptance.py"]
        assert not inspect(db.engine).has_table("acceptance_schema_v2")
    finally:
        with db.engine.begin() as c:
            c.execute(text("DROP TABLE IF EXISTS acceptance_schema_v2"))
            migrator.table.drop(c,checkfirst=True)
