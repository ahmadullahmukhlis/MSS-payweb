from datetime import datetime,timezone,timedelta
import json
import pytest
from sqlalchemy import select
from pyweb.database import Database
from pyweb.queue import Queue,Job
from pyweb.notification_queue_adapter import NotificationJobs
from pyweb.notification_expiration_policy import NotificationExpiry
from pyweb.notification_windowed_queue import WindowedNotifications,DeliveryTooEarly

def setup():
    db=Database("sqlite://")
    Job.__table__.create(db.engine)
    q=Queue(db);calls=[]
    jobs=NotificationJobs(q,{"mail":lambda *a:calls.append(a)})
    now=[datetime.now(timezone.utc)]
    allowed=[True]
    service=WindowedNotifications(jobs,clock=lambda:now[0],consent=lambda *a:allowed[0])
    entry={"channel":"mail","delivery_id":"x","recipient":"user","message":{"text":"hello"}}
    expiry=NotificationExpiry(now[0]+timedelta(minutes=1),timedelta(minutes=2))
    return db,q,service,entry,expiry,now,allowed,calls

def test_window_and_current_consent():
    db,q,s,entry,expiry,now,allowed,calls=setup()
    identity=s.dispatch(entry,expiry,actor="operator",authorize=lambda *a:True)
    with db.transaction() as session:payload=json.loads(session.get(Job,identity).payload)
    with pytest.raises(DeliveryTooEarly):s.deliver(payload)
    now[0]=expiry.created_at
    allowed[0]=False
    assert s.deliver(payload)=={"state":"suppressed"} and not calls
    allowed[0]=True
    assert s.deliver(payload)=={"state":"submitted"}
    assert calls==[("x","user",{"text":"hello"})]
    now[0]=expiry.expires_at
    assert s.deliver(payload)=={"state":"expired"} and len(calls)==1

def test_policy_and_transaction_rollback():
    db,q,s,entry,expiry,now,allowed,calls=setup()
    with pytest.raises(PermissionError):s.dispatch(entry,expiry,actor="operator",authorize=lambda *a:False)
    with pytest.raises(RuntimeError):
        with db.transaction() as session:
            s.dispatch(entry,expiry,actor="operator",authorize=lambda *a:True,session=session)
            raise RuntimeError("rollback")
    with db.transaction() as session:assert session.scalar(select(Job.id)) is None

def test_expiration_rechecked_after_consent():
    db,q,s,entry,expiry,now,allowed,calls=setup()
    now[0]=expiry.created_at
    def consent(*args):
        now[0]=expiry.expires_at
        return True
    s.consent=consent
    assert s.deliver({"delivery":entry,"expiry":expiry.as_dict()})=={"state":"expired"}
    assert not calls
