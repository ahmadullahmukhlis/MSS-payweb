import pytest
from datetime import datetime,timedelta,timezone
from pyweb.filesystem_retention_plan import RetentionPolicy
def test_retention():
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    d=timedelta(days=1)
    p=RetentionPolicy(d)
    assert p.deadline(t)==t+d
    assert not p.eligible(t,t)
    assert p.eligible(t,t+d)
    assert not p.eligible(t,t+d,protected=True)
    assert p.plan([("a",t,False),("b",t,True)],t+d)==("a",)
    with pytest.raises(ValueError): RetentionPolicy(timedelta(0))
