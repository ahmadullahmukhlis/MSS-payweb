from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.telemetry_bounded_retention import prune

class RetentionRecord(Model):
    __tablename__="test_telemetry_retention"
    id:Mapped[int]=mapped_column(primary_key=True)
    recorded:Mapped[int]=mapped_column()

def test_retention():
    db=Database("sqlite://")
    RetentionRecord.__table__.create(db.engine)
    with db.transaction() as s:s.add_all([RetentionRecord(recorded=1),RetentionRecord(recorded=2),RetentionRecord(recorded=3)])
    opts=dict(timestamp_column="recorded",before=3,limit=1)
    assert prune(db,RetentionRecord,**opts)=={"selected":1,"deleted":0}
    assert prune(db,RetentionRecord,**opts,confirmed=True)=={"selected":1,"deleted":1}
    assert prune(db,RetentionRecord,**opts)=={"selected":1,"deleted":0}
