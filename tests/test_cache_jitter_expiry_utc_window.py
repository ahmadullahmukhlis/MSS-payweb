from datetime import datetime,timezone
from zoneinfo import ZoneInfo
from pyweb.cache_ttl_jitter_policy import jitter_expiring_between

def test_expiry_window_across_repeated_hour():
    zone=ZoneInfo("America/New_York")
    lower=datetime(2026,11,1,1,45,tzinfo=zone,fold=0)
    upper=datetime(2026,11,1,1,30,tzinfo=zone,fold=1)
    started=datetime(2026,11,1,5,0,tzinfo=timezone.utc)
    assert jitter_expiring_between(["a"],3600,0,started=started,lower=lower,upper=upper)==("a",)
