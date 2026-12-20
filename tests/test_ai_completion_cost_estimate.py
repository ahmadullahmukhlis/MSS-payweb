import pytest
from decimal import Decimal
from pyweb.ai_usage import CompletionResult
from pyweb.ai_completion_cost_estimate import TokenPrice,estimate_cost
def run(a=1000,b=500,price=TokenPrice('2','4'),model='m',total=None):
    return estimate_cost(CompletionResult('',model,a,b,a+b if total is None else total),{'m':price})

def test_input_cost():
    assert run()['input_cost']==Decimal('0.002')

def test_output_cost():
    assert run()['output_cost']==Decimal('0.002')

def test_total_cost():
    assert run()['total_cost']==Decimal('0.004')

def test_zero_usage():
    assert run(0,0)['total_cost']==0

def test_free_price():
    assert run(price=TokenPrice('0','0'))['total_cost']==0

def test_unknown_model():
    with pytest.raises(ValueError): run(model='other')

def test_negative_usage():
    with pytest.raises(ValueError): run(-1)

def test_inconsistent_usage():
    with pytest.raises(ValueError): run(total=1)

def test_invalid_price():
    with pytest.raises(ValueError): run(price=TokenPrice('NaN','1'))

def test_negative_price():
    with pytest.raises(ValueError): run(price=TokenPrice('-1','1'))
