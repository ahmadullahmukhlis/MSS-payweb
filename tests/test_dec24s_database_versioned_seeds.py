import pytest
from sqlalchemy import select
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.database_seed_plan import SeedPlan,Seeder
from pyweb.database_versioned_seeds import VersionedSeeds,SeedCompletion

class Item(Model):
    __tablename__="versioned_seed_test_item"
    id:Mapped[int]=mapped_column(primary_key=True)
    value:Mapped[int]

def setup():
    db=Database("sqlite://")
    for model in (Item,SeedCompletion):model.__table__.create(db.engine)
    return db

def add(s,rng):
    s.add(Item(value=rng.randrange(100000)))
    return 1

def service(db,release="v1",namespace="app"):
    return VersionedSeeds(db,SeedPlan([Seeder("parent",add),Seeder("child",add,("parent",))]),
                          namespace=namespace,release=release)

def run(s,**options):
    return s.run(**{"actor":"admin","authorize":lambda *a:True,**options})

def test_release_replay_dependency_and_inventory():
    db=setup();s=service(db)
    assert run(s,names=["child"],seed=42)["executed"]==2
    assert run(s,seed=42)["skipped"]==2
    assert s.inventory(actor="admin",authorize=lambda *a:True)=={
        "parent":{"seed":42,"records":1},"child":{"seed":42,"records":1}}
    with pytest.raises(ValueError):run(s,seed=43)
    assert run(service(db,"v2"),seed=42)["total"]==2
    assert run(service(db,namespace="other"),seed=42)["total"]==2
    with db.transaction() as session:assert len(session.scalars(select(Item)).all())==6

def test_whole_plan_rollback_and_recovery():
    db=setup();s=service(db)
    with pytest.raises(ValueError):run(s,max_records=1)
    with db.transaction() as session:
        assert session.scalars(select(Item)).all()==[]
        assert session.scalars(select(SeedCompletion)).all()==[]
    assert run(s)["executed"]==2

def test_full_authorization_even_for_skips():
    db=setup();s=service(db)
    run(s)
    with pytest.raises(PermissionError):run(s,authorize=lambda a,n,r,k:k=="parent")
    with pytest.raises(PermissionError):s.inventory(actor="admin",authorize=lambda *a:False)
