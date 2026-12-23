
import pytest
from pyweb.event_testing import EventRecorder

def test_temporal_assertions():
    clock=iter([1,2,3,4])
    r=EventRecorder(clock=lambda:next(clock),copy_payload=True)
    r.record("start")
    checkpoint=r.checkpoint()
    r.record("item",{"id":1})
    r.record("item",{"id":2})
    r.record("end")
    r.assert_before("start","end")
    r.assert_adjacent("item","end")
    r.assert_counts({"start":1,"item":2,"end":1})
    r.assert_payload_at("item",1,{"id":2})
    assert len(r.matching("item",lambda p:p["id"]==2))==1
    r.assert_matching_count("item",lambda p:p["id"]>0,2)
    assert r.duration("item")==1
    r.assert_duration_at_most("item",1)
    assert r.last_since(checkpoint,"item").payload=={"id":2}
    r.assert_prefix_since(checkpoint,"item","item")
    with pytest.raises(AssertionError):
        r.assert_before("end","start")
    with pytest.raises(AssertionError):
        r.assert_duration_at_most("item",0)
    with pytest.raises(AssertionError):
        r.assert_counts({"item":2})
