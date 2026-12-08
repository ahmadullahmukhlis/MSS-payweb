from pyweb.database import Database
from pyweb.queue import Queue,Job
from pyweb.queue_job_state_counts_by_handler import handler_counts
def test_counts():
    db=Database("sqlite://")
    Job.__table__.create(db.engine)
    q=Queue(db)
    q.register("mail",lambda p:None)
    q.dispatch("mail")
    assert handler_counts(q,names=["mail","other"])=={"mail":{"pending":1},"other":{}}
