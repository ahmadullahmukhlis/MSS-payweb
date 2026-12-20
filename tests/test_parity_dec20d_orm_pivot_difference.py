from itertools import repeat
import pytest
from pyweb.orm_pivot_difference import pivot_difference

def test_pivot_sync():
    assert pivot_difference([1,2],[2,3])=={"attach":frozenset({3}),"detach":frozenset({1}),"keep":frozenset({2})}
    with pytest.raises(ValueError):pivot_difference([],repeat(1))
