from datetime import datetime,timezone,timedelta
import pytest
from pyweb.notification_digest_queue import DigestQueue,DigestEvent
from pyweb.notification_queue_adapter import NotificationJobs

class Queue:
    def register(self,*args):pass

def event(identity,payload,stamp=None):
    return DigestEvent(identity,"u","mail","orders",stamp or datetime(2026,1,1,tzinfo=timezone.utc),payload)

def prepare(events,**options):
    service=DigestQueue(NotificationJobs(Queue(),{"mail":lambda *a:None}))
    return service.prepare("window",events,**{"actor":"admin","authorize":lambda *a:True,
        "consent":lambda *a:True,"render":lambda r,c,t,records:{"records":list(records)},**options})

def test_policy_cannot_change_approved_or_later_event_payload():
    a={"amount":1};b={"amount":2}
    def authorize(actor,row):
        row.payload["amount"]=999
        b["amount"]=777
        return True
    result=prepare([event("a",a),event("b",b)],authorize=authorize)
    assert [r["payload"]["amount"] for r in result[0]["message"]["records"]]==[1,2]
    assert a=={"amount":1}

def test_invalid_later_event_precedes_policy_and_render():
    calls=[]
    with pytest.raises(ValueError):
        prepare([event("a",{}),event("a",{})],authorize=lambda *a:calls.append(a) or True)
    assert calls==[]

def test_window_is_half_open_and_utc_normalized():
    start=datetime(2026,1,1,tzinfo=timezone.utc)
    end=start+timedelta(hours=1)
    zone=timezone(timedelta(hours=4,minutes=30))
    result=prepare([event("a",{},start.astimezone(zone))],window=(start,end))
    assert result[0]["message"]["records"][0]["occurred_at"]==start.isoformat()
    for stamp in (start-timedelta(seconds=1),end):
        with pytest.raises(ValueError,match="outside"):
            prepare([event("b",{},stamp)],window=(start,end))
    with pytest.raises(ValueError):prepare([],window=(end,start))
