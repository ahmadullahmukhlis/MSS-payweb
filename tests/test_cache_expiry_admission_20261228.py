import pytest
from datetime import datetime,timedelta,timezone
from pyweb import cache_expiry_window as m

now=datetime(2026,1,1,tzinfo=timezone.utc)
d=timedelta(seconds=10)

def test_constructor_normalizes_utc():
    zone=timezone(timedelta(hours=4))
    w=m.ExpiryWindow(now.astimezone(zone),d,d)
    assert w.created.tzinfo is timezone.utc
    assert m.ExpiryWindow.from_dict(w.as_dict())==w

def test_invalid_duration_and_deadline():
    for args in ((None,d,d),(now,1,d),(now,-d,d),(datetime.max.replace(tzinfo=timezone.utc),d,d)):
        with pytest.raises(ValueError):m.ExpiryWindow(*args)

def test_future_entry_not_served():
    w=m.ExpiryWindow(now+d,d,d)
    assert w.state(now)=="expired" and not w.read_policy(now)["serve"]
    assert w.remaining(now)==w.fresh_remaining(now)==w.stale_remaining(now)==timedelta(0)

def test_empty_inventory_validates_clock_and_lead():
    with pytest.raises(ValueError):m.expiry_inventory({},now.replace(tzinfo=None))
    with pytest.raises(ValueError):m.expiry_refresh_candidates({},now,lead=-d)

def test_lifetime_ceilings_and_conditional_renewal():
    w=m.ExpiryWindow(now,d,d)
    capped=m.expiry_merge_limits(w,fresh_limit=d/2,stale_limit=d*2)
    assert capped.fresh==d/2 and capped.stale==d
    assert m.expiry_renew_if_expired(w,now+d) is w
    assert m.expiry_renew_if_expired(w,now+2*d).created==now+2*d
