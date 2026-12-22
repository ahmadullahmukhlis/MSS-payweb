from pyweb import queue_worker_shutdown_loop as m
from types import SimpleNamespace
import asyncio,pytest
def run(v):return asyncio.run(v)
def queue():return SimpleNamespace(once=lambda:True)

def test_worker_async_call():
    assert run(m.worker_async_call(lambda:1))==1

def test_worker_async_stop():
    assert run(m.worker_async_stop(lambda:False)) is False

def test_worker_async_backoff():
    assert run(m.worker_async_backoff(queue(),lambda:False,max_polls=1,max_jobs=1))['jobs']==1

def test_worker_async_combine_stop():
    assert run(m.worker_async_combine_stop(lambda:False,lambda:True)())

def test_worker_async_deadline():
    assert run(m.worker_async_deadline(queue(),lambda:False,seconds=1,clock=lambda:0,max_jobs=1,max_polls=1))['jobs']==1

def test_worker_async_until_idle():
    assert run(m.worker_async_until_idle(SimpleNamespace(once=lambda:False),lambda:False))['reason']=='idle'

def test_worker_async_require_idle():
    assert run(m.worker_async_require_idle(SimpleNamespace(once=lambda:False),lambda:False))['jobs']==0

def test_worker_async_observer():
    assert run(m.worker_async_observer(lambda v:None)({'kind':'start'})) is None

def test_worker_report_remaining():
    assert m.worker_report_remaining({'polls':1,'jobs':1,'idle':0},max_polls=2,max_jobs=2)=={'polls':1,'jobs':1}

def test_worker_async_timed():
    assert run(m.worker_async_timed(queue(),lambda:False,clock=lambda:0,max_jobs=1,max_polls=1))['seconds']==0
