import pytest
from pyweb.cache_bounded_memoization_scope import MemoScope
def test_scope():
    scope=MemoScope(limit=1)
    assert scope.remember("a",lambda:None) is None
    assert scope.remember("a",lambda:42) is None
    with pytest.raises(RuntimeError):scope.remember("b",lambda:1)
    scope.clear()
    assert scope.remember("b",lambda:2)==2
