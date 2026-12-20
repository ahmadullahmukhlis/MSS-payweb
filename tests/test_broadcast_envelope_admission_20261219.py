import pytest
from pyweb import distributed_broadcast_payload_validation as m
def publish(c,p):return (c,p)
def entry():return ("orders.a","created",{"id":1})

def test_validate_name():
    with pytest.raises(ValueError):m.validate_strict_name("a\n")

def test_encode_envelope():
    with pytest.raises(ValueError):m.encode_strict_envelope("a",float("nan"))

def test_prepare_event():
    assert m.prepare_event(*entry())["envelope"]["event"]=="created"

def test_event_digest():
    assert len(m.event_digest("a",{}))==64

def test_prepare_events():
    with pytest.raises(ValueError):m.prepare_events([entry()],max_total=1)

def test_publication_summary():
    assert m.publication_summary(m.prepare_events([entry()]))["count"]==1

def test_publish_strict():
    assert m.publish_strict(publish,*entry())[0]=="orders.a"

def test_publish_authorized():
    with pytest.raises(PermissionError):m.publish_strict_authorized(publish,*entry(),actor=1,authorize=lambda *a:False)

def test_publish_batch():
    assert len(m.publish_strict_batch(publish,[entry()],actor=1,authorize=lambda *a:True))==1

def test_event_report():
    assert m.event_report([entry()])["channels"]=={"orders.a":1}
