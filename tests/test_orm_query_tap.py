from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.orm_query_tap import compose
class ComposeItem(Model):
    __tablename__="compose_items_test"
    id:Mapped[int]=mapped_column(primary_key=True)
    active:Mapped[bool]
def test_compose():
    db=Database("sqlite://")
    ComposeItem.__table__.create(db.engine)
    with db.transaction() as s:
        ComposeItem.create(s,active=True)
        ComposeItem.create(s,active=False)
        q=compose(ComposeItem.query(s),lambda q:q.where("active",True))
        assert q.count()==1
