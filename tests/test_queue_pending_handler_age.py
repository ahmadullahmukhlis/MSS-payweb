from pyweb.database import Database
from pyweb.queue import Queue,Job
from pyweb.queue_pending_handler_age import pending_age
def test_age():
    db=Database("sqlite://")
    Job.__table__.create(db.engine)
    q=Queue(db)
    with db.transaction() as s:s.add(Job(name="mail",payload="null",available=10,state="pending"))
    assert pending_age(q,now=20)==[{"name":"mail","age_seconds":10,"ready_count":1}]
