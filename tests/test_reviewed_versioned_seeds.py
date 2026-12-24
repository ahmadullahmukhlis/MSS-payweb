import pytest
from sqlalchemy import select
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.database_seed_plan import SeedPlan,Seeder
from pyweb.database_versioned_seeds import VersionedSeeds,SeedCompletion

class Entry(Model):
    __tablename__="reviewed_seed_entries"
    id:Mapped[int]=mapped_column(primary_key=True)
    value:Mapped[int]

def add(s,rng):
    s.add(Entry(value=rng.randrange(100)))
    return 1

@pytest.fixture
def service():
    db=Database("sqlite://")
    for model in (Entry,SeedCompletion):model.__table__.create(db.engine)
    s=VersionedSeeds(db,SeedPlan([Seeder("a",add),Seeder("b",add,("a",))]),namespace="app",release="v1")
    yield s
    db.engine.dispose()

def auth(**opts):return {"actor":1,"authorize":lambda *a:True,**opts}
def review(s,**opts):return s.review(**auth(**opts))
def apply(s,r,**opts):return s.apply_review(r,**auth(confirmed=True,**opts))
def entries(s):
    with s.db.transaction() as db:return len(db.scalars(select(Entry)).all())

def test_preview_is_read_only(service):
    r=review(service,names=["b"])
    assert r["names"]==["a","b"] and r["expected"]=={"a":None,"b":None}
    assert entries(service)==0

def test_reviewed_apply(service):
    assert apply(service,review(service))["executed"]==2
    assert entries(service)==2

def test_review_replay_rejected(service):
    r=review(service)
    apply(service,r)
    with pytest.raises(RuntimeError):apply(service,r)
    assert entries(service)==2

def test_fresh_review_skips_completed(service):
    apply(service,review(service))
    assert apply(service,review(service))["skipped"]==2
    assert entries(service)==2

def test_conflict_after_first_claim_rolls_back(service):
    r=review(service)
    with service.db.transaction() as db:
        db.add(SeedCompletion(namespace="app",release="v1",name="b",seed=0,records=1))
    with pytest.raises(RuntimeError):apply(service,r)
    assert entries(service)==0
    assert service.inventory(**auth())["a"] is None

def test_reauthorize(service):
    with pytest.raises(PermissionError):apply(service,review(service),authorize=lambda *a:False)
    assert entries(service)==0

def test_confirmation(service):
    with pytest.raises(PermissionError):service.apply_review(review(service),**auth())

def test_digest_binds_budget(service):
    r=review(service);r["max_records"]=1
    with pytest.raises(ValueError):apply(service,r)

def test_record_budget_rollback(service):
    with pytest.raises(ValueError):apply(service,review(service,max_records=1))
    assert entries(service)==0 and all(v is None for v in service.inventory(**auth()).values())

def test_seed_mismatch(service):
    apply(service,review(service,seed=1))
    with pytest.raises(ValueError):review(service,seed=2)
