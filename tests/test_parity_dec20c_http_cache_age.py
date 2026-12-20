from datetime import datetime
from zoneinfo import ZoneInfo
from pyweb.http_cache_age import cache_age

def test_cache_age_dst():
    zone=ZoneInfo("America/New_York")
    before=datetime(2026,3,8,1,30,tzinfo=zone)
    after=datetime(2026,3,8,3,30,tzinfo=zone)
    assert cache_age(before,after)==3600
    assert cache_age(before,after,4000)==4000
