
import pytest
from pyweb.billing_fx_quote_lifetime import FXQuote,convert_quote
Q=FXQuote("USD","AFN","70",100,200)
def run(amount=100,**kw):
    opts=dict(source="USD",target="AFN",now=150)
    opts.update(kw)
    return convert_quote(Q,amount,**opts)
def test_age_exact(): assert run(max_age=50)==7000
def test_age_exceeded():
    with pytest.raises(ValueError): run(max_age=49)
def test_zero_age(): assert run(now=100,max_age=0)==7000
def test_target_exact(): assert run(max_target_minor=7000)==7000
def test_target_over():
    with pytest.raises(ValueError): run(max_target_minor=6999)
def test_negative_target():
    with pytest.raises(ValueError): run(amount=-100,max_target_minor=6999)
def test_zero_target(): assert run(amount=0,max_target_minor=0)==0
@pytest.mark.parametrize("opts", [{"max_age":True},{"max_age":-1},{"max_target_minor":1.5}])
def test_invalid_limit(opts):
    with pytest.raises(ValueError): run(**opts)
