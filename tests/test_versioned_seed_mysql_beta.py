import os
import pytest
from sqlalchemy import inspect,select,func
from sqlalchemy.orm import Mapped,mapped_column
from sqlalchemy.schema import CreateTable
from sqlalchemy.dialects import mysql
from pyweb.database import Database,Model
from pyweb.database_seed_plan import Seeder,SeedPlan
from pyweb.database_versioned_seeds import VersionedSeeds,SeedCompletion


class BetaSeedEntry(Model):
    __tablename__="beta_versioned_seed_entry"
    id:Mapped[int]=mapped_column(primary_key=True)
    value:Mapped[int]


@pytest.fixture
def db():
    database=Database(os.environ.get("MSS_ORM_TEST_DATABASE","sqlite://"))
    tables=(SeedCompletion.__table__,BetaSeedEntry.__table__)
    created=[]
    try:
        if any(inspect(database.engine).has_table(table.name) for table in tables):
            pytest.fail("Use a dedicated empty seed acceptance database")
        for table in tables:
            table.create(database.engine)
            created.append(table)
        yield database
    finally:
        for table in reversed(created):table.drop(database.engine,checkfirst=True)
        database.dispose()


def add(session,rng):
    session.add(BetaSeedEntry(value=rng.randrange(100000)))
    return 1


def service(db,namespace="app",release="v1",callback=add):
    return VersionedSeeds(db,SeedPlan([Seeder("Base",callback),
        Seeder("base",callback,("Base",))]),namespace=namespace,release=release)


AUTH={"actor":"admin","authorize":lambda *args:True}


def count(db,model):
    with db.transaction() as session:
        return session.scalar(select(func.count()).select_from(model))


def test_mysql_ledger_identity_ddl():
    ddl=str(CreateTable(SeedCompletion.__table__).compile(dialect=mysql.dialect()))
    assert ddl.count("COLLATE utf8mb4_bin")==3


def test_case_sensitive_identities_and_replay(db):
    seeds=service(db)
    assert seeds.run(seed=42,**AUTH)["executed"]==2
    assert seeds.run(seed=42,**AUTH)["skipped"]==2
    assert service(db,namespace="APP").run(seed=42,**AUTH)["executed"]==2
    assert count(db,BetaSeedEntry)==4
    assert count(db,SeedCompletion)==4


def test_versioned_seed_rollback_and_retry(db):
    seeds=service(db)
    with pytest.raises(ValueError):seeds.run(max_records=1,**AUTH)
    assert count(db,BetaSeedEntry)==count(db,SeedCompletion)==0
    assert seeds.run(**AUTH)["executed"]==2


def test_reviewed_replay_and_mismatch(db):
    seeds=service(db)
    review=seeds.review(seed=7,**AUTH)
    assert seeds.apply_review(review,confirmed=True,**AUTH)["executed"]==2
    with pytest.raises(RuntimeError):seeds.apply_review(review,confirmed=True,**AUTH)
    with pytest.raises(ValueError):seeds.run(seed=8,**AUTH)
    assert count(db,BetaSeedEntry)==2


def test_rollback_callback_detected(db):
    def abort(session,rng):
        add(session,rng)
        session.rollback()
        return 1
    with pytest.raises(RuntimeError,match="Seeder ended"):
        service(db,callback=abort).run(**AUTH)
    assert count(db,SeedCompletion)==count(db,BetaSeedEntry)==0
