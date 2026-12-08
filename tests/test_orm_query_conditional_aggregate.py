from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.orm_query_conditional_aggregate import conditional_counts
class ConditionalItem(Model):
    __tablename__="conditional_count_test"
    id:Mapped[int]=mapped_column(primary_key=True)
    active:Mapped[bool]
def test_counts():
    db=Database("sqlite://")
    ConditionalItem.__table__.create(db.engine)
    with db.transaction() as s:
        ConditionalItem.create(s,active=True)
        ConditionalItem.create(s,active=False)
        q=ConditionalItem.query(s).where("active",True)
        assert conditional_counts(q,{"active":ConditionalItem.active.is_(True),"inactive":ConditionalItem.active.is_(False)})=={"active":1,"inactive":0}
