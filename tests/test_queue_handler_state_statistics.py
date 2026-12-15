from pyweb.database import Database
from pyweb.queue import Queue,Job
import pytest

def test_queue_stats_by_handler():
    db=Database("sqlite:///:memory:")
    Job.__table__.create(db.engine)
    q=Queue(db)
    q.register("alpha",lambda data:None)
    q.register("beta",lambda data:None)
    q.dispatch("alpha")
    q.dispatch("alpha")
    q.dispatch("beta")
    assert q.stats()=={"pending":3}
    assert q.stats(name="alpha")=={"pending":2}
    assert q.stats(name="beta")=={"pending":1}
    with pytest.raises(ValueError,match="Unknown job"):q.stats(name="unknown")
    db.engine.dispose()
