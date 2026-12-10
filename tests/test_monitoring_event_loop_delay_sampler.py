import asyncio
from pyweb.monitoring_event_loop_delay_sampler import sample_delay
def test_delay():
    ticks=iter([0,2,3,4])
    async def sleep(interval):pass
    result=asyncio.run(sample_delay(interval=1,samples=2,clock=lambda:next(ticks),sleep=sleep))
    assert result=={"samples":2,"max_delay_seconds":1,"mean_delay_seconds":0.5}
