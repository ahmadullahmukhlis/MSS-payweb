import pytest
from pyweb import collection_analysis as c

@pytest.mark.parametrize("size,step,expected", [
    (3,1,[[0,1,2],[1,2,3],[2,3,4],[3,4,5]]),
    (2,2,[[0,1],[2,3],[4,5]]),
    (2,3,[[0,1],[3,4]]),
    (6,1,[[0,1,2,3,4,5]]),
    (7,1,[]),
    (1,5,[[0],[5]]),
])
def test_window_iterator(size,step,expected):
    assert c.sliding(iter(range(6)),size,step)==expected

def test_empty_window():
    assert c.sliding(iter([]),2)==[]

def test_invalid_window():
    with pytest.raises(ValueError):
        c.sliding([1],True)

def test_mode_preserves_tie_order():
    assert c.mode_all(iter([3,2,3,2,1]))==[3,2]

def test_mode_empty():
    assert c.mode_all([])==[]
