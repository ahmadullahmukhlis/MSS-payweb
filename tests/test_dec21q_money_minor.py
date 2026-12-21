import pytest
from fractions import Fraction
from pyweb.money_minor import Money as M
def money(n): return M(n,"USD")
def test_min(): assert money(1).minimum(money(2))==money(1)
def test_max(): assert money(1).maximum(money(2))==money(2)
def test_clamp(): assert money(10).clamp(money(2),money(5))==money(5)
def test_within(): assert money(2).within(money(2),money(5))
def test_delta(): assert money(2).delta(money(5))==money(3)
def test_scale():
    assert M(120,"USD").rescale_exact(1)==M(12,"USD",1)
    with pytest.raises(ValueError): M(121,"USD").rescale_exact(1)
def test_zero(): assert M.zero("usd")==money(0)
def test_sum():
    assert M.sum_all([money(1),money(2)],currency="USD")==money(3)
    with pytest.raises(ValueError): M.sum_all([M(1,"AFN")],currency="USD")
def test_round(): assert money(15).round_increment(10)==money(20) and money(-25).round_increment(10)==money(-20)
def test_ratio(): assert money(1).ratio(money(3))==Fraction(1,3)
