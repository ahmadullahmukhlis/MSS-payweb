from pyweb.database import Database
from pyweb.queue import Queue,Job
from pyweb.queue_terminal_payload_retention import redact

def test_retention():
    db=Database("sqlite://")
    Job.__table__.create(db.engine)
    q=Queue(db)
    with db.transaction() as s:
        done=Job.create(s,name="job",payload='{"private":1}',available=10,state="done").id
        pending=Job.create(s,name="job",payload="{}",available=10,state="pending").id
    assert redact(q,before=20)=={"selected":[done],"redacted":0}
    assert redact(q,before=20,confirmed=True)["redacted"]==1
    with db.transaction() as s:
        assert s.get(Job,done).payload=="null"
        assert s.get(Job,pending).payload=="{}"
