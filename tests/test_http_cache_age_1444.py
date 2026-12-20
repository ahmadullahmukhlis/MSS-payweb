import pytest
from datetime import datetime, timezone, timedelta
from pyweb.http_cache_age import cache_age
def test_age():
    t=datetime(2020,1,1,tzinfo=timezone.utc)
    assert cache_age(t,t)==0
    assert cache_age(t,t+timedelta(seconds=5))==5
    assert cache_age(t,t,10)==10
    assert cache_age(t,t-timedelta(seconds=5))==0
    with pytest.raises(ValueError): cache_age(t,t,-1)
