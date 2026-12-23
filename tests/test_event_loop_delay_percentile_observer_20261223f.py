import pytest,asyncio
from pyweb import monitoring_event_loop_delay_sampler as m

def test_delay_settings():
    with pytest.raises(ValueError):m.delay_settings(10,1000)

def test_delay_inventory():
    assert m.delay_inventory([0,.01])==(0,.01)

def test_delay_percentile():
    assert m.delay_percentile([.01,.02,.03],95)==.03

def test_delay_summary():
    assert m.delay_summary([0,1])['mean_delay_seconds']==.5

def test_delay_exceedances():
    assert m.delay_exceedances([.1,.2],.1)==1

def test_delay_slo():
    assert not m.delay_slo([0,1],threshold=.1)['met']

def test_delay_require_slo():
    with pytest.raises(RuntimeError):m.delay_require_slo([1],threshold=0)

def test_sample_delay_values():
    clock=iter([0,.1])
    async def sleep(n):pass
    assert asyncio.run(m.sample_delay_values(interval=.05,samples=1,clock=lambda:next(clock),sleep=sleep))==(.05,)

def test_sample_delay_report():
    clock=iter([0,.1])
    async def sleep(n):pass
    assert asyncio.run(m.sample_delay_report(interval=.05,samples=1,clock=lambda:next(clock),sleep=sleep))['samples']==1

def test_sample_delay_checked():
    clock=iter([0,.1])
    async def sleep(n):pass
    assert asyncio.run(m.sample_delay_checked(threshold=.1,interval=.05,samples=1,clock=lambda:next(clock),sleep=sleep))['slo']['met']
