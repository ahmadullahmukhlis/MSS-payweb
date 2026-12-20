import pytest
from pyweb import broadcast_transaction_publish as m
from unittest.mock import patch
from types import SimpleNamespace
def session(active=True):return SimpleNamespace(in_transaction=lambda:active)

def test_validate_channel():
    with pytest.raises(ValueError):m.validate_channel("a\n")

def test_encode_payload():
    with pytest.raises(ValueError):m.encode_payload({"x":float("nan")})

def test_prepare_broadcast():
    assert m.prepare_broadcast("a",1)=={"channel":"a","payload":"1"}

def test_prepare_batch():
    with pytest.raises(ValueError):m.prepare_encoded_batch([("a",1),("b",2)],max_total=1)

def test_require_transaction():
    with pytest.raises(RuntimeError):m.require_transaction(session(False))

def test_publish_checked():
    with patch.object(m.Broadcast,"create",return_value=SimpleNamespace(id=1)) as p:assert m.publish_encoded_checked(session(),"a",1)==1;assert p.call_args.kwargs["payload"]=="1"

def test_publish_batch():
    with patch.object(m.Broadcast,"create",side_effect=[SimpleNamespace(id=1),SimpleNamespace(id=2)]):assert m.publish_encoded_batch(session(),[("a",1),("b",2)])==(1,2)

def test_batch_summary():
    assert m.encoded_batch_summary(m.prepare_encoded_batch([("a",1),("a",2)]))["channels"]=={"a":2}

def test_publish_authorized():
    with pytest.raises(PermissionError):m.publish_encoded_authorized(session(),"u","a",1,authorize=lambda a,c:False)

def test_publish_report():
    with patch.object(m.Broadcast,"create",return_value=SimpleNamespace(id=1)):assert m.publish_encoded_report(session(),[("a",1)])["count"]==1
