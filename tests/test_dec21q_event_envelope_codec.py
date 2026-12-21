import pytest
from datetime import datetime,timezone,timedelta
from pyweb import event_envelope_codec as e
T=datetime(2026,1,1,tzinfo=timezone.utc)
def event(name="test",t=T): return e.EventEnvelope.build(name,{"x":None,"y":1},now=t)
def test_age(): assert event().age_seconds(T+timedelta(seconds=2))==2
def test_window(): assert event().within_window(T,T+timedelta(seconds=1)) and not event().within_window(T,T)
def test_has(): assert event().payload_has("x") and not event().payload_has("z")
def test_require():
    assert event().require_payload("x")=={"x":None}
    with pytest.raises(KeyError): event().require_payload("z")
def test_rename():
    a=event();b=a.with_name("new");assert b.name=="new" and b.event_id==a.event_id
def test_digest(): assert event().payload_digest()==event("other").payload_digest()
def test_unique():
    a=event();assert e.unique_envelopes([a,a])==(a,)
    with pytest.raises(ValueError): e.unique_envelopes([a,a.with_name("other")])
def test_counts(): assert e.event_name_counts([event(),event()])=={"test":2}
def test_order():
    a,b=event(t=T+timedelta(days=1)),event();assert e.chronological_envelopes([a,b])==(b,a)
def test_replay():
    a,b=event("later",T+timedelta(days=1)),event("first");assert e.replay_envelopes([a,b,b],lambda row:row.name)==("first","later")
