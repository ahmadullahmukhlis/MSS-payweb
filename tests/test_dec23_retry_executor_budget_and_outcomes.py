import asyncio
import pytest
from pyweb.retry_executor import Retrier

def test_retry_execution_controls():
    delays=[]
    r=Retrier().with_attempts(4).notify(lambda *args:None).retry_result(lambda value:value==0)
    assert r.without_notifications().on_retry is None
    assert r.without_result_retry().result_predicate is None
    assert r.with_delay_budget(3).policy.attempts==3
    assert r.with_execution_budget(5,1).policy.attempts==2
    with pytest.raises(ValueError): r.with_execution_budget(0,1)
    assert r.run_call(lambda x,y:x+y,2,y=3,sleep=delays.append)==5
    assert asyncio.run(r.run_call_async(lambda x:x+1,2,sleep=lambda d:None))==3
    outcome=r.run_outcome(lambda attempt:0 if attempt<3 else 7,sleep=delays.append)
    assert outcome=={"ok":True,"attempts":3,"value":7,"error":None}
    failed=r.run_outcome(lambda attempt:0,sleep=lambda d:None)
    assert not failed["ok"] and failed["attempts"]==4
    result=asyncio.run(r.run_outcome_async(lambda attempt:attempt-1,sleep=lambda d:None))
    assert result["ok"] and result["attempts"]==2
    assert r.wrap(lambda x:x+1,sleep=lambda d:None)(3)==4
    assert asyncio.run(r.wrap_async(lambda x:x+2,sleep=lambda d:None)(3))==5
