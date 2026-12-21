from pyweb import queue_worker_bounded_drain as m
import asyncio
import pytest
class Q:
    def __init__(self,n): self.n=n
    async def once(self):
        if self.n==0: return False
        self.n-=1;return True

def test_drain_clock():
    assert m.drain_clock(lambda:1)==1

def test_drain_validate_report():
    assert m.drain_validate_report({'iterations':1,'reason':'idle'})['iterations']==1

def test_async_drain_call():
    assert asyncio.run(m.async_drain_call(lambda:True))

def test_drain_async():
    assert asyncio.run(m.drain_async(Q(2)))=={'iterations':2,'reason':'idle'}

def test_drain_async_elapsed():
    assert asyncio.run(m.drain_async_elapsed(Q(0),clock=lambda:0))['elapsed_seconds']==0

def test_drain_async_require_idle():
    assert asyncio.run(m.drain_async_require_idle(Q(0)))['reason']=='idle'

def test_drain_remaining_iterations():
    assert m.drain_remaining_iterations({'iterations':2,'reason':'idle'},5)==3

def test_drain_report_counts():
    assert m.drain_report_counts([{'iterations':2,'reason':'idle'}])['iterations']==2

def test_drain_async_queue_set():
    assert asyncio.run(m.drain_async_queue_set({'a':Q(2),'b':Q(2)},max_iterations=2))['unvisited']==('b',)

def test_drain_queue_set_report():
    assert m.drain_queue_set_report({'reports':{'a':{'iterations':0,'reason':'idle'}},'unvisited':()})['complete']

def test_cancellation_before_dispatch():
    q=Q(1)
    assert asyncio.run(m.drain_async(q,cancelled=lambda:True))['reason']=='cancelled'
    assert q.n==1
