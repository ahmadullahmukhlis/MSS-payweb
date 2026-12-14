from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Model,Database
from pyweb.orm_scoped_grouped_aggregation import grouped_summary
class GroupItem(Model):
    __tablename__="group_summary_test_item"
    id:Mapped[int]=mapped_column(primary_key=True)
    owner:Mapped[int]
    category:Mapped[str]
    amount:Mapped[int]
def test_summary():
    db=Database("sqlite://")
    GroupItem.__table__.create(db.engine)
    with db.transaction() as s:
        s.add_all([GroupItem(id=1,owner=1,category="a",amount=3),GroupItem(id=2,owner=1,category="a",amount=4),GroupItem(id=3,owner=2,category="a",amount=99)])
        s.flush()
        assert grouped_summary(GroupItem.query(s).where("owner",1),"category","amount")==[{"group":"a","count":2,"sum":7}]
