import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
from pyweb.orm_lazy_load_guard import guard_lazy_loads,LazyLoadViolation

class Base(DeclarativeBase):pass
class Item(Base):
    __tablename__="guard_column_budget"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]

def test_column_budget():
    engine=create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        row=Item(id=1,name="a")
        session.add(row)
        session.flush()
        session.expire(row,["name"])
        with guard_lazy_loads(session,max_column_loads=1) as report:
            assert row.name=="a"
            session.expire(row,["name"])
            with pytest.raises(LazyLoadViolation,match="column-load budget"): _=row.name
            assert report.column_loads==2 and report.blocked==1
        assert row.name=="a"
    engine.dispose()
