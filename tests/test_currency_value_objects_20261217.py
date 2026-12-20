import pytest
from pyweb import money_minor as m

def test_task_1():
    """Parse decimal amounts into currency-aware value."""
    assert m.Money.parse("1.25","afn").minor==125

def test_task_2():
    """Expose decimal amount."""
    assert str(m.Money(125,"AFN").amount())=="1.25"

def test_task_3():
    """Add compatible money."""
    assert m.Money(10,"AFN").plus(m.Money(5,"AFN")).minor==15

def test_task_4():
    """Subtract compatible money."""
    assert m.Money(10,"AFN").minus(m.Money(5,"AFN")).minor==5

def test_task_5():
    """Negate amount."""
    assert m.Money(10,"AFN").negate().minor==-10

def test_task_6():
    """Reject cross-currency comparison."""
    with pytest.raises(ValueError):
        m.Money(10,"AFN").compare(m.Money(10,"USD"))

def test_task_7():
    """Allocate without losing minor units."""
    assert [x.minor for x in m.Money(10,"AFN").allocate([1,1,1])]==[4,3,3]

def test_task_8():
    """Rescale monetary amounts."""
    assert m.Money(125,"AFN").rescale(3).minor==1250

def test_task_9():
    """Serialize currency and scale."""
    assert m.Money(3,"AFN").as_dict()=={"minor":3,"currency":"AFN","places":2}

def test_task_10():
    """Restore a strict money document."""
    assert m.Money.from_dict({"minor":3,"currency":"AFN","places":2})==m.Money(3,"AFN")
