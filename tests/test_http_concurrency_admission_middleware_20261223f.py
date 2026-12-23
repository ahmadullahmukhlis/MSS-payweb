import pytest,asyncio
from pyweb import monitoring_http_inflight_gauge as m

def test_concurrency_limit():
    with pytest.raises(ValueError):m.concurrency_limit(True)

def test_gauge_try_enter():
    g=m.InFlight();assert m.gauge_try_enter(g,1) and not m.gauge_try_enter(g,1)

def test_gauge_headroom():
    assert m.gauge_headroom(m.InFlight(),5)==5

def test_gauge_reset_peak():
    g=m.InFlight();g.enter();g.leave();assert m.gauge_reset_peak(g)==1 and g.peak==0

def test_gauge_report():
    assert not m.gauge_report(m.InFlight(),1)['saturated']

def test_gauge_slot():
    g=m.InFlight()
    with m.gauge_slot(g,1):assert g.active==1
    assert g.active==0

def test_overload_headers():
    assert (b'retry-after',b'5') in m.overload_headers(5)

def test_concurrency_middleware():
    g=m.InFlight();g.enter();messages=[]
    async def send(msg):messages.append(msg)
    async def app(*args):raise AssertionError('Must reject')
    asyncio.run(m.concurrency_middleware(app,gauge=g,maximum=1)({'type':'http','method':'GET'},None,send));assert messages[0]['status']==503 and g.active==1

def test_gauge_require_idle():
    g=m.InFlight();g.enter()
    with pytest.raises(RuntimeError):m.gauge_require_idle(g)

def test_gauge_saturation_ratio():
    g=m.InFlight();g.enter();assert m.gauge_saturation_ratio(g,2)==.5
