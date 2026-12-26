from types import SimpleNamespace
from sqlalchemy import create_engine,select
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
from pyweb.orm_query_distinct_values import distinct_scoped_page

class Base(DeclarativeBase):pass
class Item(Base):
    __tablename__="distinct_page_items"
    id:Mapped[int]=mapped_column(primary_key=True)
    tenant:Mapped[int]
    value:Mapped[int|None]

def test_distinct_scope_and_null_order():
    engine=create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add_all([Item(tenant=1,value=v) for v in [1,1,2,None]]+[Item(tenant=2,value=99)])
        session.flush()
        query=SimpleNamespace(session=session,model=Item,_select=lambda:select(Item).where(Item.tenant==1))
        first=distinct_scoped_page(query,["value"],per_page=2)
        assert first["data"]==({"value":1},{"value":2})
        assert first["total"]==3 and first["has_next"]
        assert distinct_scoped_page(query,["value"],page=2,per_page=2)["data"]==({"value":None},)
        assert distinct_scoped_page(query,["value"],per_page=1,nulls_first=True)["data"]==({"value":None},)
    engine.dispose()
