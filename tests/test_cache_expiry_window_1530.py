import pytest
from datetime import datetime,timedelta,timezone
from pyweb.cache_expiry_window import ExpiryWindow
def test_window():
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    d=timedelta(seconds=5)
    w=ExpiryWindow(t,d,d)
    assert w.state(t)=="fresh"
    assert w.state(t+d)=="stale"
    assert w.state(t+2*d)=="expired"
    with pytest.raises(ValueError): w.state(t.replace(tzinfo=None))
    with pytest.raises(ValueError): ExpiryWindow(t,-d,d)
