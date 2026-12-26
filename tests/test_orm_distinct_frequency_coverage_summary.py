from types import SimpleNamespace
from sqlalchemy import create_engine,select
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
from pyweb.orm_query_distinct_count import distinct_frequency_coverage

class Base(DeclarativeBase):pass
class Item(Base):
    __tablename__="frequency_coverage"
    id:Mapped[int]=mapped_column(primary_key=True)
    value:Mapped[int|None]

def test_coverage():
    engine=create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add_all([Item(value=v) for v in [1,1,1,2,None]])
        session.flush()
        q=SimpleNamespace(model=Item,session=session,_select=lambda:select(Item))
        assert distinct_frequency_coverage(q,["value"])=={"groups":2,"rows":4,"singleton_groups":1,"duplicate_groups":1,"duplicate_rows":2}
        assert distinct_frequency_coverage(q,["value"],include_null=True)["groups"]==3
    engine.dispose()
