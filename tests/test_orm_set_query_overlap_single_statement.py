from types import SimpleNamespace
from sqlalchemy import create_engine,select,event
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
from pyweb.orm_query_union_records import set_query_overlap

class Base(DeclarativeBase):pass
class Item(Base):
    __tablename__="overlap_snapshot"
    id:Mapped[int]=mapped_column(primary_key=True)

def test_overlap_single_execution():
    engine=create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add_all([Item(id=i) for i in range(1,4)])
        session.flush()
        calls=[]
        @event.listens_for(engine,"before_cursor_execute")
        def observe(*args):calls.append(1)
        def q(stmt):return SimpleNamespace(model=Item,session=session,_select=lambda:stmt)
        assert set_query_overlap(q(select(Item).where(Item.id<=2)),q(select(Item).where(Item.id>=2)),"id")=={"union":3,"intersection":1,"ratio":1/3}
        assert len(calls)==1
    engine.dispose()
