from types import SimpleNamespace
from sqlalchemy import create_engine,select
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
from pyweb.orm_query_conditional_aggregate import conditional_counts,conditional_metrics

class Base(DeclarativeBase):pass
class Item(Base):
    __tablename__="composite_conditional"
    tenant:Mapped[int]=mapped_column(primary_key=True)
    id:Mapped[int]=mapped_column(primary_key=True)
    amount:Mapped[int]

def test_composite_scope():
    engine=create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add_all([Item(tenant=1,id=1,amount=10),Item(tenant=2,id=1,amount=90),Item(tenant=1,id=2,amount=5)])
        session.flush()
        query=SimpleNamespace(model=Item,session=session,_select=lambda:select(Item).where(Item.tenant==1))
        assert conditional_counts(query,{"large":Item.amount>6},include_total=True)=={"large":1,"total":2}
        assert conditional_metrics(query,{"sum":("sum","amount",Item.amount>0)})=={"sum":15}
    engine.dispose()
