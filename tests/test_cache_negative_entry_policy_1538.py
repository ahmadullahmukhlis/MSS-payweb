import pytest
from datetime import datetime,timedelta,timezone
from pyweb.cache_negative_entry_policy import NegativeEntry
def test_negative_entry():
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    d=timedelta(seconds=30)
    e=NegativeEntry.create("not_found",t,d)
    assert e.active(t)
    assert not e.active(t+d)
    assert e.remaining(t+d/2)==d/2
    assert e.remaining(t+2*d)==timedelta(0)
    assert e.as_dict()["reason"]=="not_found"
    with pytest.raises(ValueError): NegativeEntry.create("forbidden",t,d)
    with pytest.raises(ValueError): NegativeEntry.create("empty_result",t,timedelta(days=2))
