import pytest
from pyweb import testing_eventual_assertions as m
class Clock:
    def __init__(self):self.now=0
    def __call__(self):return self.now
    def sleep(self,seconds):self.now+=seconds

def test_assert_eventually_true():
    assert m.assert_eventually_true(lambda:True,timeout=0)

def test_assert_eventually_equal():
    assert m.assert_eventually_equal(lambda:5,5,timeout=0)==5

def test_assert_eventually_contains():
    assert m.assert_eventually_contains(lambda:[1],1,timeout=0)==[1]

def test_assert_eventually_count():
    assert m.assert_eventually_count(lambda:[1,2],2,timeout=0)==2

def test_assert_eventually_greater():
    assert m.assert_eventually_greater(lambda:4,3,timeout=0)==4

def test_poll_samples():
    c=Clock();assert m.poll_samples(c,3,interval=1,sleep=c.sleep)==(0,1,2)

def test_assert_stable():
    assert m.assert_stable(lambda:1,1,3,interval=0,sleep=lambda _:None)==(1,1,1)

def test_assert_monotonic():
    c=Clock();assert m.assert_monotonic(c,3,strict=True,interval=1,sleep=c.sleep)==(0,1,2)

def test_eventually_all():
    assert m.eventually_all([lambda:1,lambda:2],timeout=0)==(1,2)

def test_assert_eventually_true_async():
    import asyncio
    async def ready():return True
    assert asyncio.run(m.assert_eventually_true_async(ready)) is True
