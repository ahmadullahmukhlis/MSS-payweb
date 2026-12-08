from sqlalchemy import select
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.orm_query_scalar_subquery import scalar_subquery
class ScalarItem(Model):
    __tablename__="scalar_subquery_items_test"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]
def test_scalar():
    db=Database("sqlite://")
    ScalarItem.__table__.create(db.engine)
    with db.transaction() as s:
        item=ScalarItem.create(s,name="x")
        assert s.scalar(select(scalar_subquery(ScalarItem.query(s).where("id",item.id),"name")))=="x"
