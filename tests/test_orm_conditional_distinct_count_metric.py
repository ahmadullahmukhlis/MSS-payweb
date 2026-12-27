from sqlalchemy import create_engine
from sqlalchemy.orm import Mapped,mapped_column,Session
from pyweb.database import Model
from pyweb.orm_query_conditional_aggregate import conditional_metrics
class Item(Model):
    __tablename__="conditional_distinct_metric"
    id:Mapped[int]=mapped_column(primary_key=True)
    tenant:Mapped[int]
    amount:Mapped[int|None]
def test_conditional_distinct():
    engine=create_engine("sqlite://")
    Item.__table__.create(engine)
    try:
        with Session(engine) as s:
            s.add_all([Item(tenant=1,amount=v) for v in [1,1,2,None]]+[Item(tenant=2,amount=9)])
            s.flush()
            q=Item.query(s).where("tenant",1)
            assert conditional_metrics(q,{"unique":("count_distinct","amount",Item.amount>0),"count":("count","amount",Item.amount>0)})=={"unique":2,"count":3}
    finally:engine.dispose()
