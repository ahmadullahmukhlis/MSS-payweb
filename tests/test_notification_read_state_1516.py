import pytest
from datetime import datetime,timedelta,timezone
from pyweb.notification_read_state import ReadState
def test_state():
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    s=ReadState(t)
    assert s.unread
    r=s.mark_read(t)
    assert not r.unread
    assert r.mark_read(t+timedelta(seconds=1))==r
    assert r.mark_unread()==s
    with pytest.raises(ValueError): s.mark_read(t-timedelta(seconds=1))
