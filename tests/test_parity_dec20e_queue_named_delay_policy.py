import pytest
from pyweb.queue_named_delay_policy import ScheduledAdmission,JobDelay

def test_earliest_dispatch(monkeypatch):
    obj=object.__new__(ScheduledAdmission)
    obj.rules={"mail":JobDelay(30,90)}
    monkeypatch.setattr(obj,"dispatch",lambda actor,name,payload,**kw:kw["delay"])
    assert obj.delay_bounds("mail")== (30,90)
    assert obj.dispatch_earliest("actor","mail")==30
    with pytest.raises(PermissionError):obj.delay_bounds("other")
