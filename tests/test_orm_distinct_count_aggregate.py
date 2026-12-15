from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model

class AggregateRecord925(Model):
    __tablename__="aggregate_record_925"
    id:Mapped[int]=mapped_column(primary_key=True)
    category:Mapped[str|None]=mapped_column(nullable=True)

def test_count_operations_respect_query_scope():
    db=Database("sqlite:///:memory:")
    AggregateRecord925.__table__.create(db.engine)
    with db.transaction() as s:
        s.add_all([AggregateRecord925(category=v) for v in ("a","a","b",None)])
        s.flush()
        q=AggregateRecord925.query(s)
        assert q.aggregate("category","count")==3
        assert q.aggregate("category","count_distinct")==2
        assert q.where("category","a").aggregate("category","count_distinct")==1
    db.engine.dispose()
