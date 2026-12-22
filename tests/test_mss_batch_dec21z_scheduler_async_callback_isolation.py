from pyweb import scheduler_callback_isolation as m
import asyncio
import pytest
async def good(): return 1
async def bad(): raise ValueError('private')

def test_async_invoke_callback():
    assert asyncio.run(m.async_invoke_callback(good))==1

def test_run_async_isolated():
    assert m.failed_names(asyncio.run(m.run_async_isolated({'a':good,'b':bad})))==('b',)

def test_run_async_selected():
    assert m.successful_names(asyncio.run(m.run_async_selected({'a':good},['a'])))==('a',)

def test_retry_async_failed():
    assert m.successful_names(asyncio.run(m.retry_async_failed({'b':good},{'outcomes':(m.Outcome('b',False,'ValueError'),)},confirmed=True)))==('b',)

def test_async_callback_report():
    assert asyncio.run(m.async_callback_report({'a':good}))['count']==1

def test_async_require_success():
    assert asyncio.run(m.async_require_success({'a':good}))['failed']==()

def test_outcome_index():
    assert m.outcome_index(asyncio.run(m.run_async_isolated({'a':good})))['a'].succeeded

def test_outcome_changes():
    assert m.outcome_changes({'outcomes':(m.Outcome('a',False,'ValueError'),)},{'outcomes':(m.Outcome('a',True),)})['changed']==('a',)

def test_outcome_require_names():
    assert m.outcome_require_names({'outcomes':(m.Outcome('a',True),)},['a'])[0].succeeded

def test_outcome_success_ratio():
    assert m.outcome_success_ratio(asyncio.run(m.run_async_isolated({'a':good,'b':bad})))==0.5

def test_failure_hook_isolation():
    async def hook(name,error): raise RuntimeError('private')
    result=asyncio.run(m.run_async_isolated({'a':bad,'b':good},on_failure=hook))
    assert m.successful_names(result)==('b',)
    assert result['hook_failures']==({'name':'a','error_type':'RuntimeError'},)
