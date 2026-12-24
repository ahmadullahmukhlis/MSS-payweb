import asyncio
import pytest
from pyweb.scheduler_callback_isolation import run_callbacks,run_isolated,run_async_isolated,retry_failed

async def async_work():
    return None

@pytest.mark.parametrize("runner",[run_callbacks,lambda callbacks,**opts:run_isolated(callbacks,**opts)["outcomes"]])
def test_coroutine_is_failure_not_false_success(runner):
    calls=[]
    result=runner({"async":async_work,"factory":lambda:async_work(),"next":lambda:calls.append("next")})
    assert [row.succeeded for row in result]==[False,False,True]
    assert [row.error_type for row in result[:2]]==["TypeError","TypeError"]
    assert calls==["next"]

def test_async_failure_hook_is_not_silently_ignored():
    async def hook(name,error):
        pass
    def fail():
        raise ValueError("task")
    result=run_callbacks({"a":fail},on_failure=hook,isolate_observer=True)
    assert result[0].observer_error_type=="TypeError"
    result=run_isolated({"a":fail},on_failure=hook)
    assert result["hook_failures"]==({"name":"a","error_type":"TypeError"},)

def test_observer_failure_propagates_when_not_isolated():
    async def hook(name,error):
        pass
    def fail():
        raise ValueError()
    with pytest.raises(TypeError):
        run_callbacks({"a":fail},on_failure=hook)

def test_async_runner_still_executes_async_work():
    calls=[]
    async def work():
        calls.append(1)
    result=asyncio.run(run_async_isolated({"a":work}))
    assert result["outcomes"][0].succeeded
    assert calls==[1]

def test_retry_requires_confirmation_and_uses_same_contract():
    result=run_isolated({"a":async_work})
    with pytest.raises(PermissionError):
        retry_failed({"a":async_work},result)
    assert retry_failed({"a":async_work},result,confirmed=True)["outcomes"][0].error_type=="TypeError"
