from datetime import datetime,timedelta,timezone
import pytest
from pyweb.cache_expiry_window import ExpiryWindow,expiry_refresh_schedule

def test_prioritize_refresh():
    now=datetime(2026,1,1,tzinfo=timezone.utc)
    s=timedelta(seconds=10)
    windows={"fresh":ExpiryWindow(now,s,s),"stale":ExpiryWindow(now-s,s,s),
             "expired":ExpiryWindow(now-2*s,s,s)}
    report=expiry_refresh_schedule(windows,now,lead=s,limit=2)
    assert [x["key"] for x in report["selected"]] == ["expired","stale"]
    assert report["deferred"]==1 and report["due"]==3
    assert report["selected"][0]["ttl_seconds"]==0

def test_invalid():
    with pytest.raises(ValueError):
        expiry_refresh_schedule({},datetime(2026,1,1))
