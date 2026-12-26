import pytest
from pyweb.cache_singleflight_loader import SingleFlight,singleflight_require_idle,singleflight_report,singleflight_stats_delta

def test_sync_statistics():
    flight=SingleFlight()
    before=singleflight_require_idle(flight)
    assert before["waiting"]==0
    assert flight.load("key",lambda:42)==42
    after=singleflight_report(flight.statistics())
    assert after["requests"]==1
    assert singleflight_stats_delta(before,flight.statistics())["started"]==1
    with pytest.raises(ValueError):singleflight_stats_delta(before,{k:v for k,v in before.items() if k!="waiting"})
