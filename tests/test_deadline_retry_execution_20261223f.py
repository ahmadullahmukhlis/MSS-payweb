import pytest
import asyncio
from pyweb import retry_deadline_admission as m

def test_retry_remaining():
    assert m.retry_remaining(1,3,5)==3

def test_retry_policy():
    with pytest.raises(ValueError): m.retry_policy(base=5,cap=1)

def test_retry_admit():
    assert m.retry_admit(m.retry_policy(idempotent=True),1,0,31,503).reason=='deadline'

def test_retry_timeout():
    assert m.retry_timeout(m.retry_policy(),0,10,maximum=4)==4

def test_retry_after_seconds():
    assert m.retry_after_seconds('10')==10

def test_retry_response_decision():
    from types import SimpleNamespace
    r=SimpleNamespace(status_code=503,headers={'Retry-After':'2'})
    assert m.retry_response_decision(r,m.retry_policy(idempotent=True),1,0,1).delay==2

def test_run_retry():
    from types import SimpleNamespace
    responses=iter([503,200]); waited=[]
    r=m.run_retry(lambda timeout:SimpleNamespace(status_code=next(responses),headers={}),m.retry_policy(idempotent=True),clock=lambda:0,sleep=waited.append)
    assert r.status_code==200 and len(waited)==1

def test_run_retry_async():
    from types import SimpleNamespace
    async def request(timeout): return SimpleNamespace(status_code=200,headers={})
    assert asyncio.run(m.run_retry_async(request,m.retry_policy())).status_code==200

def test_retry_schedule():
    assert m.retry_schedule(m.retry_policy(idempotent=True),503)[-1].reason=='attempt_limit'

def test_retry_budget_report():
    assert m.retry_budget_report(m.retry_policy(idempotent=False),503)['stop_reason']=='non_idempotent'
