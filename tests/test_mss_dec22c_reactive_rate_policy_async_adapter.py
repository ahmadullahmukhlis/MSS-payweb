from pyweb import reactive_action_rate_policy as m
import asyncio,pytest
from fastapi import HTTPException
class Limiter:
    def allow(self,k):return True
    def remaining(self,k):return 2

def test_action_rate_key():
    assert len(m.action_rate_key('save',1))==64

def test_action_rate_admit():
    assert len(m.action_rate_admit(Limiter(),'save',1))==64

def test_action_rate_remaining():
    assert m.action_rate_remaining(Limiter(),'save',1)==2

def test_action_rate_report():
    assert m.action_rate_report(Limiter(),'save',1)['remaining']==2

def test_action_rate_decorator():
    assert m.action_rate_decorator(Limiter(),lambda:1,'save')(lambda:3)()==3

def test_action_async_call():
    assert asyncio.run(m.action_async_call(lambda:1))==1

def test_action_rate_admit_async():
    assert len(asyncio.run(m.action_rate_admit_async(Limiter(),'save',1)))==64

def test_action_rate_decorator_async():
    assert asyncio.run(m.action_rate_decorator_async(Limiter(),lambda:1,'save')(lambda:3)())==3

def test_action_rate_policy_matrix():
    assert m.action_rate_policy_matrix(Limiter(),1,['save'])=={'save':2}

def test_action_rate_authorized_decorator():
    assert m.action_rate_authorized_decorator(Limiter(),lambda:1,'save',lambda *v:True)(lambda:3)()==3

