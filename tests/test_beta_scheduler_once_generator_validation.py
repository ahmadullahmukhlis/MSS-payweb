import pytest
from pyweb.services import Scheduler


def test_one_shot_registration_rejects_deferred_callbacks():
    scheduler=Scheduler()
    def generator():yield 1
    async def async_generator():yield 1
    async def coroutine():return 1
    for callback in (generator,async_generator,coroutine,None):
        with pytest.raises(ValueError,match="Expected synchronous callback"):
            scheduler.once_after(10,callback,now=0)
        assert scheduler.count()==0
    seen=[]
    scheduler.once_after(10,lambda:seen.append(1),now=0)
    scheduler.tick(now=10)
    assert seen==[1]
    assert scheduler.count()==0
    scheduler.tick(now=20)
    assert seen==[1]
