import pytest
from datetime import datetime,time,timezone,timedelta
from pyweb import notification_quiet_hours as q
P=q.QuietHours(time(22),time(7),"UTC")
N=datetime(2026,1,1,23,tzinfo=timezone.utc)
R={"a":P}
def test_inventory(): assert q.quiet_policy_inventory(R)==R
def test_docs(): assert q.quiet_policy_documents(R)["a"]["timezone"]=="UTC"
def test_load(): assert q.quiet_policy_from_documents(q.quiet_policy_documents(R))==R
def test_plans(): assert q.quiet_recipient_plans(R,N)["a"]["state"]=="deferred"
def test_summary(): assert q.quiet_recipient_summary(R,N)=={"deferred":1}
def test_ready(): assert q.quiet_ready_recipients(R,N.replace(hour=12))==("a",)
def test_deferred(): assert q.quiet_deferred_recipients(R,N)["a"].hour==7
def test_expired(): assert q.quiet_expired_recipients(R,N,deadlines={"a":N+timedelta(hours=1)})==("a",)
def test_next(): assert q.quiet_next_delivery(R,N).hour==7
def test_dispatch(): assert q.quiet_dispatch_plan(R,N,lambda k:False,lambda k,t:k)["results"]=={"a":"a"}
