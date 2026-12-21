from datetime import datetime,timezone
from pyweb.event_envelope_codec import EventEnvelope

def test_validate():
    e=EventEnvelope.build('order',{'id':1},now=datetime(2026,1,1,tzinfo=timezone.utc))
    assert e.validate() is e

def test_from_dict():
    e=EventEnvelope.build('order',{'id':1},now=datetime(2026,1,1,tzinfo=timezone.utc))
    assert EventEnvelope.from_dict(e.as_dict())==e

def test_to_json():
    e=EventEnvelope.build('order',{'id':1},now=datetime(2026,1,1,tzinfo=timezone.utc))
    assert 'order' in e.to_json()

def test_from_json():
    e=EventEnvelope.build('order',{'id':1},now=datetime(2026,1,1,tzinfo=timezone.utc))
    assert EventEnvelope.from_json(e.to_json())==e

def test_occurred_datetime():
    e=EventEnvelope.build('order',{'id':1},now=datetime(2026,1,1,tzinfo=timezone.utc))
    assert e.occurred_datetime().year==2026

def test_payload_bytes():
    e=EventEnvelope.build('order',{'id':1},now=datetime(2026,1,1,tzinfo=timezone.utc))
    assert e.payload_bytes()==8

def test_digest():
    e=EventEnvelope.build('order',{'id':1},now=datetime(2026,1,1,tzinfo=timezone.utc))
    assert len(e.digest())==64

def test_with_payload():
    e=EventEnvelope.build('order',{'id':1},now=datetime(2026,1,1,tzinfo=timezone.utc))
    assert e.with_payload({'id':2}).event_id==e.event_id

def test_project():
    e=EventEnvelope.build('order',{'id':1},now=datetime(2026,1,1,tzinfo=timezone.utc))
    assert e.project(['id']).payload()=={'id':1}

def test_matches():
    e=EventEnvelope.build('order',{'id':1},now=datetime(2026,1,1,tzinfo=timezone.utc))
    assert e.matches('order',e.event_id)
