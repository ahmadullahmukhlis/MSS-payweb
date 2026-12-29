import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model,SoftDeletes
from pyweb.model_tools import observe
from pyweb.observer_registry import ObserverRegistry


class BetaObservedRecord(SoftDeletes,Model):
    __tablename__="beta_soft_transition_observed"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]


class BetaPlainRecord(Model):
    __tablename__="beta_soft_transition_plain"
    id:Mapped[int]=mapped_column(primary_key=True)


@pytest.fixture
def db():
    database=Database("sqlite://")
    BetaObservedRecord.__table__.create(database.engine)
    try:yield database
    finally:database.dispose()


class Observer:
    def __init__(self):self.calls=[]
    def before_soft_delete(self,target,connection):self.calls.append("deleting")
    def after_soft_delete(self,target,connection):self.calls.append("trashed")
    def before_restore(self,target,connection):self.calls.append("restoring")
    def after_restore(self,target,connection):self.calls.append("restored")


def test_soft_delete_and_restore_events(db):
    observer=Observer()
    remove=observe(BetaObservedRecord,observer)
    try:
        with db.transaction() as session:
            row=BetaObservedRecord.create(session,name="a")
            row.name="b"
            session.flush()
            assert observer.calls==[]
            row.delete(session)
            row.restore(session)
            row.restore(session)
            row.delete(session,force=True)
        assert observer.calls==["deleting","trashed","restoring","restored"]
    finally:remove()


def test_repeated_soft_delete_is_not_a_transition(db):
    observer=Observer()
    remove=observe(BetaObservedRecord,observer)
    try:
        with db.transaction() as session:
            row=BetaObservedRecord.create(session,name="a")
            row.delete(session)
            row.delete(session)
        assert observer.calls==["deleting","trashed"]
    finally:remove()


def test_registry_inventory_and_unregister(db):
    observer=Observer()
    registry=ObserverRegistry()
    with registry.using("transitions",BetaObservedRecord,observer):
        assert registry.has_phase("transitions","before_soft_delete")
        assert registry.names_for_phase("after_restore")==("transitions",)
        assert registry.phase_counts()["after_soft_delete"]==1
    with db.transaction() as session:
        BetaObservedRecord.create(session,name="quiet").delete(session)
    assert observer.calls==[]


def test_transition_observer_failure_rolls_back(db):
    with db.transaction() as session:
        identity=BetaObservedRecord.create(session,name="a").id
    class Deny:
        def after_soft_delete(self,target,connection):raise RuntimeError("stop")
    remove=observe(BetaObservedRecord,Deny())
    try:
        with pytest.raises(RuntimeError,match="stop"):
            with db.transaction() as session:
                session.get(BetaObservedRecord,identity).delete(session)
        with db.transaction() as session:
            assert session.get(BetaObservedRecord,identity).deleted_at is None
    finally:remove()


def test_unknown_original_history_does_not_invent_transition(db):
    observer=Observer()
    remove=observe(BetaObservedRecord,observer)
    try:
        with db.transaction() as session:
            row=BetaObservedRecord.create(session,name="a")
            session.expire(row,["deleted_at"])
            row.restore(session)
        assert observer.calls==[]
    finally:remove()


def test_invalid_transition_observers():
    with pytest.raises(TypeError,match="SoftDeletes"):
        observe(BetaPlainRecord,Observer())
    class AsyncObserver:
        async def before_restore(self,target,connection):pass
    with pytest.raises(TypeError,match="synchronous"):
        observe(BetaObservedRecord,AsyncObserver())
