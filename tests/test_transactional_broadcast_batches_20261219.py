import pytest
from pyweb import broadcast_transaction_publish as m
from unittest.mock import patch
from types import SimpleNamespace
def session():return SimpleNamespace(in_transaction=lambda:True)
def entry():return ("orders.a",{"id":1})

def test_validate_limits():
    with pytest.raises(ValueError):m.validate_limits(True,1)

def test_prepare_publication():
    assert m.prepare_publication(*entry())["bytes"]==9

def test_prepare_batch():
    with pytest.raises(ValueError):m.prepare_batch([entry()],max_total=1)

def test_batch_summary():
    assert m.batch_summary(m.prepare_batch([entry()]))["count"]==1

def test_require_transaction():
    with pytest.raises(RuntimeError):m.require_transaction(SimpleNamespace(in_transaction=lambda:False))

def test_publish_checked():
    with patch.object(m,"publish_in_transaction",return_value=1):assert m.publish_checked(session(),*entry())==1

def test_publish_batch():
    with patch.object(m,"publish_in_transaction",return_value=1):assert m.publish_batch(session(),[entry()])==(1,)

def test_publish_authorized():
    with pytest.raises(PermissionError):m.publish_authorized(session(),[entry()],actor=1,authorize=lambda *a:False)

def test_batch_report():
    assert m.batch_report([entry()])["channels"]=={"orders.a":1}

def test_publish_report():
    with patch.object(m,"publish_in_transaction",return_value=1):assert m.publish_report(session(),[entry()])["ids"]==(1,)
