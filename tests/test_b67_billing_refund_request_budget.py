import pytest
from pyweb.billing_refund_request_budget import refund_batch_plan
def test_total(): assert refund_batch_plan(100,[],[10,20])["requested_minor"]==30
def test_order(): assert refund_batch_plan(100,[],[10,20])["requests"]==[{"requested_minor":10,"remaining_minor":90},{"requested_minor":20,"remaining_minor":70}]
def test_exact(): assert refund_batch_plan(100,[],[60,40])["remaining_minor"]==0
def test_overage():
    with pytest.raises(ValueError): refund_batch_plan(100,[],[60,41])
def test_pending():
    with pytest.raises(ValueError): refund_batch_plan(100,[{"id":"a","amount_minor":50,"state":"pending"}],[30,21])
def test_failed_ignored(): assert refund_batch_plan(100,[{"id":"a","amount_minor":50,"state":"failed"}],[100])["remaining_minor"]==0
def test_minimum():
    with pytest.raises(ValueError): refund_batch_plan(100,[],[20,2],minimum=5)
def test_maximum():
    with pytest.raises(ValueError): refund_batch_plan(100,[],[20,40],maximum=30)
def test_boolean():
    with pytest.raises(ValueError): refund_batch_plan(100,[],[True])
def test_request_budget():
    with pytest.raises(ValueError): refund_batch_plan(100,[],[1,2],max_requests=1)
