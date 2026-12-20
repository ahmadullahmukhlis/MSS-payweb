import pytest
from datetime import datetime,timezone,timedelta
from pyweb.scheduler_local_time_resolution import resolve_local_time
def test_local_time():
    assert resolve_local_time(datetime(2026,1,1,12),"Asia/Kabul")==datetime(2026,1,1,7,30,tzinfo=timezone.utc)
    t=datetime(2026,11,1,1,30)
    assert resolve_local_time(t,"America/New_York",ambiguous="latest")-resolve_local_time(t,"America/New_York")==timedelta(hours=1)
    with pytest.raises(ValueError): resolve_local_time(t,"America/New_York",ambiguous="reject")
    with pytest.raises(ValueError): resolve_local_time(datetime(2026,3,8,2,30),"America/New_York")
    with pytest.raises(ValueError): resolve_local_time(datetime(2026,1,1,tzinfo=timezone.utc),"UTC")
