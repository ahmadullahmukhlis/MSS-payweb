from sqlalchemy import create_engine
from sqlalchemy.orm import Mapped,mapped_column,Session
from pyweb.database import Model
from pyweb.orm_query_grouped_aggregate import aggregate_metric_page
class Item(Model):
    __tablename__="grouped_metric_ranked_page"
    id:Mapped[int]=mapped_column(primary_key=True)
    category:Mapped[int]
    amount:Mapped[int]
def test_group_page():
    engine=create_engine("sqlite://")
    Item.__table__.create(engine)
    try:
        with Session(engine) as s:
            s.add_all([Item(category=k,amount=v) for k,v in [(2,4),(1,2),(1,2),(3,1)]])
            s.flush()
            q=Item.query(s)
            options={"order_metric":"total","per_page":1}
            first=aggregate_metric_page(q,["category"],{"total":("sum","amount")},**options)
            assert first["data"]==({"category":1,"total":4},)
            assert first["total"]==3 and first["has_more"]
            assert aggregate_metric_page(q,["category"],{"total":("sum","amount")},page=2,**options)["data"]==({"category":2,"total":4},)
    finally:engine.dispose()
