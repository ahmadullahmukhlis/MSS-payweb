import pytest
from dataclasses import replace
from pyweb.billing_fx_quote_lifetime import FXQuote,convert_quote
Q=FXQuote('USD','AFN','70',100,200)
def run(q=Q,amount=100,**kw):
    opts=dict(source='USD',target='AFN',now=150)
    opts.update(kw)
    return convert_quote(q,amount,**opts)

def test_conversion():
    assert run()==7000

def test_issued_boundary():
    assert run(now=100)==7000

def test_expired_boundary():
    with pytest.raises(ValueError): run(now=200)

def test_future_issued():
    with pytest.raises(ValueError): run(now=99)

def test_pair_mismatch():
    with pytest.raises(ValueError): run(target='EUR')

def test_lifetime_cap():
    with pytest.raises(ValueError): run(max_lifetime=99)

def test_negative_amount():
    assert run(amount=-100)==-7000

def test_different_precision():
    assert run(replace(Q,target_digits=0))==70

def test_invalid_rate():
    with pytest.raises(ValueError): run(replace(Q,rate='0'))

def test_boolean_timestamp():
    with pytest.raises(ValueError): run(now=True)
