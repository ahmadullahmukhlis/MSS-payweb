import pytest
from pyweb import distributed_broadcast_payload_validation as m
def publisher(channel,envelope):return channel,envelope

def test_validate_name():
    with pytest.raises(ValueError):m.validate_name("a\n")

def test_encode_envelope():
    assert m.encode_envelope("a",1)==b'{"event":"a","data":1}'

def test_prepare_publication():
    assert m.prepare_publication("c","a",1)==("c",{"event":"a","data":1})

def test_envelope_size():
    assert m.envelope_size("a",1)==21

def test_decode_envelope():
    with pytest.raises(ValueError):m.decode_envelope(b'{"event":"a","data":1,"data":2}')

def test_prepare_batch():
    with pytest.raises(ValueError):m.prepare_batch([("c","a",1)],max_total=1)

def test_publish_batch():
    assert m.publish_batch(publisher,[("c","a",1)])[0][0]=="c"

def test_publish_authorized():
    with pytest.raises(PermissionError):m.publish_authorized(publisher,"u","c","a",1,authorize=lambda *a:False)

def test_batch_report():
    assert m.batch_report([("c","a",1)])["events"]=={"a":1}

def test_envelope_digest():
    assert len(m.envelope_digest("a",1))==64
