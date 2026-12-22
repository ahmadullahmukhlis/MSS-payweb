import pytest
from pyweb.notification_expiration_policy import *
T=datetime(2026,1,1,tzinfo=timezone.utc)
E={"a":NotificationExpiry(T,timedelta(seconds=5))}
def test_schedule():assert expiry_batch_schedule(E,T)=={"a":T}
def test_partition():assert expiry_schedule_partition({"a":T},T)["due"]==("a",)
def test_retry():assert expiry_retry_schedule(E,T,{"a":timedelta(seconds=5)})=={"a":None}
def test_report():assert expiry_schedule_report({"a":None},T)["suppressed"]==1
def test_auth():
    with pytest.raises(PermissionError):expiry_schedule_authorize({"a":T},actor=None,authorize=lambda *_:True)
def test_dispatch():assert expiry_dispatch_batch(E,T,str,lambda *a:None,actor=1,authorize=lambda *_:True)["sent"]=={"a":"a"}
def test_documents():assert expiry_schedule_documents({"a":T})=={"a":T.isoformat()}
def test_load():assert expiry_schedule_load({"a":T.isoformat()})=={"a":T}
def test_changes():assert expiry_schedule_changes({"a":None},{"a":T})["a"]["current"]==T
def test_handler():assert expiry_due_handler(E["a"],lambda:T+timedelta(seconds=5),lambda:1)()=={"sent":False}
