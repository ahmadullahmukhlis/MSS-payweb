from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model

class Metric1045(Model):
    __tablename__="metric_1045"
    id:Mapped[int]=mapped_column(primary_key=True)
    amount:Mapped[int]=mapped_column()

def test_fluent_aggregate_default():
    db=Database("sqlite:///:memory:")
    Metric1045.__table__.create(db.engine)
    with db.transaction() as s:
        s.add(Metric1045(amount=0));s.flush()
        q=Metric1045.query(s)
        assert q.aggregate_or("amount","sum",99)==0
        assert q.where("amount",1).aggregate_or("amount","sum",99)==99
    db.engine.dispose()
