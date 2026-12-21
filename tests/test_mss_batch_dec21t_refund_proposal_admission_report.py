from pyweb import billing_refund_request_budget as m
import pytest
rows=[{'id':'r1','amount_minor':200,'state':'succeeded'},{'id':'r2','amount_minor':100,'state':'pending'}]

def test_refund_available():
    assert m.refund_available(1000,rows)==700

def test_refund_request_bounds():
    assert m.refund_request_bounds(1000,rows,maximum=500)==(1,500)

def test_refund_can_request():
    assert m.refund_can_request(1000,rows,700)

def test_refund_full_plan():
    assert m.refund_full_plan(1000,rows)['remaining_minor']==0

def test_refund_plan_total():
    assert m.refund_plan_total(m.refund_plan(1000,rows,100))==100

def test_refund_plan_fraction():
    assert m.refund_plan_fraction(m.refund_plan(1000,rows,350))==0.5

def test_refund_plan_exhausted():
    assert m.refund_plan_exhausted(m.refund_plan(1000,rows,700))

def test_refund_batch_count():
    assert m.refund_batch_count(m.refund_batch_plan(1000,rows,[100,200]))==2

def test_refund_batch_summary():
    assert m.refund_batch_summary(m.refund_batch_plan(1000,rows,[100,200]))=={'count':2,'requested_minor':300,'remaining_minor':400,'exhausted':False}

def test_refund_require_reserve():
    assert m.refund_require_reserve(m.refund_plan(1000,rows,100),500)['remaining_minor']==600
