import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
from types import SimpleNamespace
from pyweb import model_tools as m

class Base(DeclarativeBase):pass
class Item(Base):
    __tablename__="observer_admission_item"
    id:Mapped[int]=mapped_column(primary_key=True)

def test_async_observer_rejected_before_installation():
    async def invalid(*args):pass
    with pytest.raises(TypeError):m.observe(Item,SimpleNamespace(before_insert=lambda *_:None,after_insert=invalid))

def test_empty_and_unmapped_observers():
    with pytest.raises(ValueError):m.observe(Item,object())
    with pytest.raises(TypeError):m.observe(object,SimpleNamespace(before_insert=lambda *_:None))

def test_partial_installation_is_removed(monkeypatch):
    original=m.event.listen;installed=[]
    def listen(target,name,callback):
        if name=="after_insert":raise RuntimeError("install failed")
        original(target,name,callback);installed.append((target,name,callback))
    monkeypatch.setattr(m.event,"listen",listen)
    with pytest.raises(RuntimeError):m.observe(Item,SimpleNamespace(before_insert=lambda *_:None,after_insert=lambda *_:None))
    assert len(installed)==1 and not m.event.contains(*installed[0])

def test_root_commit_and_savepoint_rollback():
    engine=create_engine("sqlite://");Base.metadata.create_all(engine);seen=[]
    with Session(engine) as s:
        remove=m.observe_transaction_events(s,after_commit=lambda:seen.append("commit"),after_rollback=lambda:seen.append("rollback"))
        with s.begin():
            with s.begin_nested():s.add(Item(id=1))
            with pytest.raises(ValueError):
                with s.begin_nested():raise ValueError()
            assert seen==[]
        assert seen==["commit"]
        with pytest.raises(ValueError):
            with s.begin():raise ValueError()
        assert seen==["commit","rollback"]
        remove();remove()
        with s.begin():pass
        assert seen==["commit","rollback"]
    engine.dispose()

def test_outcome_callback_validation():
    async def invalid():pass
    with Session() as s:
        with pytest.raises(TypeError):m.observe_transaction_events(s,after_commit=invalid)
