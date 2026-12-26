from datetime import datetime,timezone,timedelta
from zoneinfo import ZoneInfo
from pyweb.cache_negative_entry_policy import NegativeEntry

def test_fold_aware_expiration():
    zone=ZoneInfo("America/New_York")
    deadline=datetime(2026,11,1,1,30,tzinfo=zone,fold=1)
    entry=NegativeEntry("not_found",deadline)
    earlier=datetime(2026,11,1,1,45,tzinfo=zone,fold=0)
    assert entry.active(earlier)
    assert entry.remaining(earlier)==timedelta(minutes=45)
    assert not entry.active(deadline)
    assert not entry.active(deadline.astimezone(timezone.utc))
