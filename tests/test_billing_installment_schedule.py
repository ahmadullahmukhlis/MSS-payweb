import pytest
from datetime import date
from pyweb.billing_installment_schedule import installment_schedule, due_minor
def run(**kwargs):
    opts=dict(total=100,currency='usd',first_due=date(2028,1,31),count=3)
    opts.update(kwargs)
    return installment_schedule(**opts)

def test_conserves_total():
    assert sum(x.amount_minor for x in run())==100

def test_remainder_distribution():
    assert [x.amount_minor for x in run()]==[34,33,33]

def test_month_end_anchor():
    assert [x.due for x in run()]==[date(2028,1,31),date(2028,2,29),date(2028,3,31)]

def test_interval():
    assert run(interval_months=2)[1].due==date(2028,3,31)

def test_currency_normalization():
    assert run()[0].currency=='USD'

def test_sequence():
    assert [x.sequence for x in run()]==[1,2,3]

def test_minimum():
    with pytest.raises(ValueError): run(minimum_minor=34)

def test_invalid_currency():
    with pytest.raises(ValueError): run(currency='US')

def test_count_limit():
    with pytest.raises(ValueError): run(count=121)

def test_due_total():
    assert due_minor(run(),date(2028,2,29))==67
