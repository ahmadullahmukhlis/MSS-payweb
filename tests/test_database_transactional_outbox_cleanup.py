from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.database_transactional_outbox_cleanup import cleanup

class CleanupSample(Model):
    __tablename__="test_cleanup_service"
    id:Mapped[int]=mapped_column(primary_key=True)
    expired:Mapped[bool]

def test_cleanup():
    db=Database("sqlite://")
    CleanupSample.__table__.create(db.engine)
    with db.transaction() as s:
        s.add_all([CleanupSample(expired=True),CleanupSample(expired=False)])
        s.flush()
        assert cleanup(s,CleanupSample,CleanupSample.expired.is_(True))["deleted"]==0
        assert cleanup(s,CleanupSample,CleanupSample.expired.is_(True),confirm=True)["deleted"]==1
