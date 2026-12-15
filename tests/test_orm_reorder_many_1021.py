import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.query_extensions import reorder_many

class OrderRecord1021(Model):
    __tablename__="order_records_1021"
    id:Mapped[int]=mapped_column(primary_key=True)
    group:Mapped[int]=mapped_column()

def test_reorder_many():
    db=Database("sqlite:///:memory:")
    OrderRecord1021.__table__.create(db.engine)
    with db.transaction() as s:
        s.add_all([OrderRecord1021(id=1,group=2),OrderRecord1021(id=2,group=1),OrderRecord1021(id=3,group=1)])
        s.flush()
        q=OrderRecord1021.query(s).order_by("id")
        assert [x.id for x in reorder_many(q,[("group",False),("id",True)]).get()]==[3,2,1]
        with pytest.raises(ValueError):reorder_many(q,[("id",False),("id",True)])
    db.engine.dispose()
