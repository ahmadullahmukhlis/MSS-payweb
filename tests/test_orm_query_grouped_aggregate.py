from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.orm_query_grouped_aggregate import grouped_count
class GroupItem(Model):
    __tablename__="grouped_count_test"
    id:Mapped[int]=mapped_column(primary_key=True)
    kind:Mapped[str]
def test_groups():
    db=Database("sqlite://")
    GroupItem.__table__.create(db.engine)
    with db.transaction() as s:
        GroupItem.create(s,kind="a")
        GroupItem.create(s,kind="a")
        assert grouped_count(GroupItem.query(s),"kind")==[{"value":"a","count":2}]
