from pyweb.money_minor import Money
from decimal import Decimal
import pytest
@pytest.fixture
def m(): return Money(1000,"USD")

def test_greater_than(m):
    assert m.greater_than(Money(999,"USD"))

def test_less_than(m):
    assert m.less_than(Money(1001,"USD"))

def test_same_unit(m):
    assert not m.same_unit(Money(1000,"EUR"))

def test_with_minor(m):
    assert m.with_minor(9).minor==9

def test_add_tax(m):
    assert m.add_tax(10).minor==1100

def test_subtract_discount(m):
    assert m.subtract_discount(10).minor==900

def test_allocate_named(m):
    assert m.allocate_named({"a":1,"b":3})["b"].minor==750

def test_reconcile(m):
    assert m.reconcile([Money(300,"USD"),Money(200,"USD")]).minor==500

def test_require_balanced(m):
    assert m.require_balanced([Money(1000,"USD")]) is m

def test_remaining_after(m):
    assert m.remaining_after(Money(300,"USD")).minor==700
