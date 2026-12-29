import asyncio
import pytest
from sqlalchemy import UniqueConstraint, select, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from pyweb.database import Database, Model, SoftDeletes
from pyweb.eloquent import Eloquent, EloquentModel


class Entry(EloquentModel):
    __tablename__="beta_create_or_first_entry"
    __table_args__=(UniqueConstraint("tenant","code"),)
    __fillable__=("tenant","code","label")
    id:Mapped[int]=mapped_column(primary_key=True)
    tenant:Mapped[int]
    code:Mapped[str]
    label:Mapped[str]=mapped_column(unique=True)


class ScopedEntry(SoftDeletes,Model):
    __tablename__="beta_create_or_first_scoped"
    id:Mapped[int]=mapped_column(primary_key=True)
    code:Mapped[str]=mapped_column(unique=True)


@pytest.fixture
def db():
    database=Database("sqlite://")
    Entry.__table__.create(database.engine)
    try:yield database
    finally:database.engine.dispose()


def test_insert_and_unique_conflict_recovery(db):
    with Eloquent.transaction(db) as session:
        row=Entry.create_or_first({"tenant":1,"code":"A"},defaults={"label":"first"})
        again=Entry.create_or_first({"tenant":1,"code":"A"},defaults={"label":"unused"})
        assert again is row and row.label=="first"
        other=Entry.create_or_first({"tenant":2,"code":"A"},defaults={"label":"second"})
        assert other.id!=row.id
    with db.transaction() as session:
        assert session.scalar(select(func.count()).select_from(Entry))==2


def test_outer_rollback_does_not_commit_insert(db):
    with pytest.raises(RuntimeError,match="rollback"):
        with db.transaction() as session:
            Entry.create_or_first(session,{"tenant":1,"code":"A"},{"label":"first"})
            raise RuntimeError("rollback")
    with db.transaction() as session:
        assert session.scalar(select(func.count()).select_from(Entry))==0


def test_unrelated_unique_conflict_and_not_null_error(db):
    with db.transaction() as session:
        Entry.create_or_first(session,{"tenant":1,"code":"A"},{"label":"first"})
        with pytest.raises(IntegrityError):
            Entry.create_or_first(session,{"tenant":1,"code":"B"},{"label":"first"})
        with pytest.raises(IntegrityError):
            Entry.create_or_first(session,{"tenant":1,"code":"B"})
        assert session.is_active
        Entry.create_or_first(session,{"tenant":1,"code":"B"},{"label":"second"})


def test_invalid_lookup_and_guarded_defaults(db):
    with db.transaction() as session:
        for match in ({},{"tenant":1},{"tenant":1,"code":None}):
            with pytest.raises(ValueError):
                Entry.create_or_first(session,match,{"label":"first"})
        with pytest.raises(ValueError):
            Entry.create_or_first(session,{"tenant":1,"code":"A"},{"id":1,"label":"first"})
        with pytest.raises(ValueError):
            Entry.create_or_first(session,{"tenant":1,"code":"A"},{"code":"B"})
        with pytest.raises(ValueError):
            ScopedEntry.create_or_first(session,{"code":"A"},allowed=("code",))
        assert session.scalar(select(func.count()).select_from(Entry))==0


def test_clean_transaction_required(db):
    with db.Session() as session:
        with pytest.raises(RuntimeError):
            Entry.create_or_first(session,{"tenant":1,"code":"A"},{"label":"first"})
    with db.transaction() as session:
        session.add(Entry(tenant=1,code="pending",label="pending"))
        with pytest.raises(RuntimeError):
            Entry.create_or_first(session,{"tenant":1,"code":"A"},{"label":"first"})
        session.rollback()


def test_async_create_or_first():
    async def run():
        engine=create_async_engine("sqlite+aiosqlite://")
        try:
            async with engine.begin() as conn:
                await conn.run_sync(Entry.__table__.create)
            async with AsyncSession(engine,expire_on_commit=False) as session:
                async with session.begin():
                    row=await Entry.create_or_first_async(session,{"tenant":1,"code":"A"},
                        {"label":"first"},allowed=("tenant","code","label"))
                    again=await Entry.create_or_first_async(session,{"tenant":1,"code":"A"},
                        {"label":"unused"},allowed=("tenant","code","label"))
                    assert again is row and row.label=="first"
        finally:await engine.dispose()
    asyncio.run(run())
