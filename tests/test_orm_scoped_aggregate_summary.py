from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Model,Database
from pyweb.orm_scoped_aggregate_summary import summarize
class SummaryItem(Model):
    __tablename__="summary_test_item"
    id:Mapped[int]=mapped_column(primary_key=True)
    owner:Mapped[int]
    amount:Mapped[int]
def test_summary():
    db=Database("sqlite://")
    SummaryItem.__table__.create(db.engine)
    with db.transaction() as s:
        s.add_all([SummaryItem(id=1,owner=1,amount=5),SummaryItem(id=2,owner=2,amount=20)])
        s.flush()
        assert summarize(SummaryItem.query(s).where("owner",1),"amount")=={"rows":1,"non_null":1,"min":5,"max":5,"sum":5}
