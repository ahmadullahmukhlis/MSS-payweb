import pytest
from datetime import date
from pyweb.scheduler_nth_weekday import nth_weekday
def test_recurrence():
    assert nth_weekday(2026,1,0,1)==date(2026,1,5)
    assert nth_weekday(2026,1,0,2)==date(2026,1,12)
    assert nth_weekday(2026,1,0,-1)==date(2026,1,26)
    assert nth_weekday(2026,2,0,5) is None
    with pytest.raises(ValueError): nth_weekday(2026,1,7,1)
