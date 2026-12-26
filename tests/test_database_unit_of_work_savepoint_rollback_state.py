from types import SimpleNamespace
from sqlalchemy import create_engine,select
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,sessionmaker
from pyweb.database_unit_of_work import UnitOfWork
import pytest

class Base(DeclarativeBase):pass
class Item(Base):
    __tablename__="uow_savepoint_policy"
    id:Mapped[int]=mapped_column(primary_key=True)

def test_failed_nested_scope_does_not_mark_outer_rollback():
    engine=create_engine("sqlite://")
    Base.metadata.create_all(engine)
    db=SimpleNamespace(Session=sessionmaker(engine))
    with UnitOfWork(db).scope() as unit:
        with pytest.raises(ValueError):
            with unit.savepoint():
                unit.add(Item(id=1))
                unit.flush()
                unit.rollback_only()
                raise ValueError("abort nested")
        unit.add(Item(id=2))
    with db.Session() as session:assert session.scalars(select(Item.id)).all()==[2]
    engine.dispose()
