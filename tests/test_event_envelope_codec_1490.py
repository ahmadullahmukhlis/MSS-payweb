import pytest
from datetime import datetime,timezone
from pyweb.event_envelope_codec import EventEnvelope
def test_envelope():
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    p={"x":[1]}
    e=EventEnvelope.build("created",p,now=t)
    p["x"].append(2)
    assert e.payload()=={"x":[1]}
    assert e.as_dict()["occurred_at"]==t.isoformat()
    assert e.event_id!=EventEnvelope.build("created",{}).event_id
    with pytest.raises(ValueError): EventEnvelope.build("",{})
    with pytest.raises(ValueError): EventEnvelope.build("x",{"a":1},maximum=2)
