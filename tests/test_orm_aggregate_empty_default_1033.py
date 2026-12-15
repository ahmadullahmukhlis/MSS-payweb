from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.query_extensions import aggregate_or

class Metric1033(Model):
    __tablename__="metric_1033"
    id:Mapped[int]=mapped_column(primary_key=True)
    amount:Mapped[int]=mapped_column()

def test_aggregate_or_preserves_zero_and_scope():
    db=Database("sqlite:///:memory:")
    Metric1033.__table__.create(db.engine)
    with db.transaction() as s:
        s.add(Metric1033(amount=0));s.flush()
        q=Metric1033.query(s)
        assert aggregate_or(q,"amount","sum",99)==0
        assert aggregate_or(q.where("amount",1),"amount","sum",99)==99
        assert aggregate_or(q.where("amount",1),"amount","count",99)==0
    db.engine.dispose()
