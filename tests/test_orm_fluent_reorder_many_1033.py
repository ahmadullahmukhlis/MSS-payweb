from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model

class MultiOrder1033(Model):
    __tablename__="multi_order_1033"
    id:Mapped[int]=mapped_column(primary_key=True)
    priority:Mapped[int]=mapped_column()

def test_fluent_ordering():
    db=Database("sqlite:///:memory:")
    MultiOrder1033.__table__.create(db.engine)
    with db.transaction() as s:
        s.add_all([MultiOrder1033(id=1,priority=2),MultiOrder1033(id=2,priority=1),MultiOrder1033(id=3,priority=1)])
        s.flush()
        q=MultiOrder1033.query(s).order_by("id")
        assert [row.id for row in q.reorder_many([("priority",False),("id",True)]).get()]==[3,2,1]
        assert [row.id for row in q.get()]==[1,2,3]
    db.engine.dispose()
