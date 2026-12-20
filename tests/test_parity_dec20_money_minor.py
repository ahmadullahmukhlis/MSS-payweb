import pytest
from pyweb.money_minor import Money

def test_money_operations():
    amount=Money(101,"USD")
    assert [m.minor for m in amount.split(3)] == [34,34,33]
    assert amount.percentage("50") == Money(50,"USD")
    with pytest.raises(TypeError):
        amount.percentage(0.5)
