import asyncio
import pytest
from pyweb.notification_retry_execution import RetryPolicy,RetryingNotifications

P={"actor":"u","authorize":lambda *a:True}
def run(fn):asyncio.run(fn())
def service(channels,**opts):
    return RetryingNotifications(channels,b"k"*32,namespace="app",**opts)

def test_backoff():
    p=RetryPolicy(attempts=5,delay=1,maximum_delay=3)
    assert [p.backoff(i) for i in range(1,6)]==[1,2,3,3,3]

def test_stable_key():
    async def channel(*a):return True
    s=service({"mail":channel,"sms":channel})
    a=s.delivery_keys("u","op",{"a":1,"b":2})
    assert a==s.delivery_keys("u","op",{"b":2,"a":1})
    assert a["mail"]!=a["sms"]
    assert a!=s.delivery_keys("u","op2",{"a":1,"b":2})

def test_rejected_retried():
    async def main():
        seen=[]
        async def channel(r,m,k):seen.append(k);return len(seen)>1
        s=service({"mail":channel},policy=RetryPolicy(delay=0))
        result=await s.deliver("r","op",{},**P)
        assert result["outcomes"][0].accepted and result["attempts"]=={"mail":2}
        assert len(set(seen))==1
    run(main)

def test_unknown_blocked():
    async def main():
        async def channel(*args):raise OSError("private")
        s=service({"mail":channel},policy=RetryPolicy(delay=0,retry_errors=("OSError",)))
        result=await s.deliver("r","op",{},**P)
        assert result["blocked"]=={"mail":"idempotency_required"} and result["attempts"]=={"mail":1}
    run(main)

def test_idempotent_retry():
    async def main():
        seen=[]
        async def channel(r,m,k):
            seen.append(k)
            if len(seen)==1:raise OSError()
            return True
        s=service({"mail":channel},policy=RetryPolicy(delay=0,retry_errors=("OSError",),idempotent=("mail",)))
        result=await s.deliver("r","op",{},**P)
        assert result["outcomes"][0].accepted and len(seen)==2 and seen[0]==seen[1]
    run(main)

def test_accepted_not_replayed():
    async def main():
        calls=[]
        async def yes(*a):calls.append(1);return True
        async def no(*a):return False
        s=service({"mail":yes,"sms":no},policy=RetryPolicy(delay=0,attempts=3))
        result=await s.deliver("r","op",{},**P)
        assert result["attempts"]=={"mail":1,"sms":3} and calls==[1]
    run(main)

def test_full_admission():
    async def main():
        async def channel(*a):pytest.fail("Unauthorized delivery")
        s=service({"mail":channel,"sms":channel})
        with pytest.raises(PermissionError):await s.deliver("r","op",{},actor="u",authorize=lambda a,r,n:n=="mail")
    run(main)

def test_policy_rechecked():
    async def main():
        calls=[]
        async def channel(*a):calls.append(1);return False
        s=service({"mail":channel},policy=RetryPolicy(delay=0))
        with pytest.raises(PermissionError):await s.deliver("r","op",{},actor="u",authorize=lambda *a:not calls)
        assert calls==[1]
    run(main)

def test_payload_isolation():
    async def main():
        payload={"items":[1]};seen=[]
        async def channel(r,m,k):seen.append(list(m["items"]));m["items"].append(2);return False
        s=service({"mail":channel},policy=RetryPolicy(delay=0,attempts=2))
        await s.deliver("r","op",payload,**P)
        assert seen==[[1],[1]] and payload=={"items":[1]}
    run(main)

def test_timeout_unknown():
    async def main():
        async def channel(*a):
            try:await asyncio.sleep(10)
            except asyncio.CancelledError:return True
        s=service({"mail":channel},policy=RetryPolicy(delay=0,retry_errors=("DeadlineOutcomeUnknown",)))
        result=await s.deliver("r","op",{},seconds=.01,deadline=1,**P)
        assert result["outcomes"][0].error_type=="DeadlineOutcomeUnknown"
        assert result["attempts"]=={"mail":1}
    run(main)
