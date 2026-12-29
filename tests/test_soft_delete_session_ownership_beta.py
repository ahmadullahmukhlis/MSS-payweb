import asyncio
import pytest
from sqlalchemy import select
from sqlalchemy.orm import Mapped,mapped_column
from sqlalchemy.ext.asyncio import AsyncSession,create_async_engine
from pyweb.database import Database,Model,SoftDeletes


class BetaSoftRecord(SoftDeletes,Model):
    __tablename__="beta_soft_delete_owner"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]


@pytest.fixture
def db(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"soft-delete.db"))
    BetaSoftRecord.__table__.create(db.engine)
    try:yield db
    finally:db.dispose()


def test_wrong_session_cannot_soft_delete(db):
    with db.transaction() as owner:
        row=BetaSoftRecord.create(owner,name="record")
        with db.transaction() as other:
            with pytest.raises(ValueError):row.delete(other)
        assert row.deleted_at is None


def test_detached_record_cannot_restore(db):
    with db.transaction() as session:
        row=BetaSoftRecord.create(session,name="record")
        row.delete(session)
        identity=row.id
    with db.transaction() as session:
        with pytest.raises(ValueError):row.restore(session)
        actual=session.get(BetaSoftRecord,identity)
        assert actual.deleted_at is not None
        actual.restore(session)
        assert actual.deleted_at is None


def test_transient_and_invalid_force_rejected(db):
    with db.transaction() as session:
        row=BetaSoftRecord(name="transient")
        with pytest.raises(ValueError):row.delete(session)
        with pytest.raises(ValueError):row.restore(session)
        row=BetaSoftRecord.create(session,name="persistent")
        with pytest.raises(ValueError):row.delete(session,force="false")
        assert row.deleted_at is None


def test_pending_physical_delete_cannot_restore(db):
    with db.transaction() as session:
        row=BetaSoftRecord.create(session,name="record")
        session.delete(row)
        with pytest.raises(ValueError):row.restore(session)
        session.flush()
        assert session.scalar(select(BetaSoftRecord.id)) is None


def test_rollback_restores_soft_delete(db):
    with db.transaction() as session:
        identity=BetaSoftRecord.create(session,name="record").id
    with pytest.raises(RuntimeError,match="rollback"):
        with db.transaction() as session:
            session.get(BetaSoftRecord,identity).delete(session)
            raise RuntimeError("rollback")
    with db.transaction() as session:
        assert session.get(BetaSoftRecord,identity).deleted_at is None


def test_async_pending_delete_cannot_be_restored():
    async def run():
        engine=create_async_engine("sqlite+aiosqlite://")
        try:
            async with engine.begin() as connection:
                await connection.run_sync(BetaSoftRecord.__table__.create)
            async with AsyncSession(engine,expire_on_commit=False) as session:
                async with session.begin():
                    row=await BetaSoftRecord.create_async(session,name="record")
                    await session.delete(row)
                    with pytest.raises(ValueError):await row.restore_async(session)
                    with pytest.raises(ValueError):await row.delete_async(session)
                    await session.flush()
        finally:await engine.dispose()
    asyncio.run(run())
