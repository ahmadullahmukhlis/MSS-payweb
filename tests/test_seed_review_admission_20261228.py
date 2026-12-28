import pytest
from sqlalchemy import select
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.database_seed_plan import Seeder,SeedPlan
from pyweb.database_versioned_seeds import VersionedSeeds,SeedCompletion

class Entry(Model):
    __tablename__="seed_admission_entry"
    id:Mapped[int]=mapped_column(primary_key=True)

def add(s,rng):s.add(Entry());return 1
@pytest.fixture
def service():
    db=Database("sqlite://")
    for model in (Entry,SeedCompletion):model.__table__.create(db.engine)
    yield VersionedSeeds(db,SeedPlan([Seeder("a",add),Seeder("b",add,("a",))]),namespace="app",release="v1")
    db.dispose()
def auth(**kw):return {"actor":1,"authorize":lambda *_:True,**kw}

def test_invalid_digest_before_authorization(service):
    review=service.review(**auth());review["digest"]="0"*64
    with pytest.raises(ValueError):service.apply_review(review,confirmed=True,**auth(authorize=lambda *_:pytest.fail("authorization")))

def test_review_snapshot_before_authorization(service):
    review=service.review(**auth())
    def authorize(*args):review["expected"].clear();review["names"].clear();return True
    assert service.apply_review(review,confirmed=True,**auth(authorize=authorize))["executed"]==2

def test_bad_review_inventory(service):
    review=service.review(**auth());review["names"]={}
    with pytest.raises(ValueError):service.apply_review(review,confirmed=True,**auth())

def test_corrupt_prior_receipt_rejected(service):
    with service.db.transaction() as s:s.add(SeedCompletion(namespace="app",release="v1",name="a",seed=0,records=-1))
    with pytest.raises(ValueError):service.run(**auth())
    with service.db.transaction() as s:assert s.scalars(select(Entry)).all()==[]

def test_zero_record_seeder_replays(service):
    svc=VersionedSeeds(service.db,SeedPlan([Seeder("zero",lambda *_:0)]),namespace="app",release="v2")
    assert svc.run(**auth())["executed"]==1
    assert svc.run(**auth())["skipped"]==1
