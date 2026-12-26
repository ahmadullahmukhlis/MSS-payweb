import pytest
from pyweb.cache_bounded_memoization_scope import MemoScope

def test_awaitable_rejected_without_consuming_capacity():
    scope=MemoScope(limit=1)
    async def loader():return 1
    with pytest.raises(TypeError):scope.remember("a",loader)
    assert not scope.contains("a")
    assert scope.remaining()==1
    assert scope.remember("a",lambda:2)==2
    assert scope.remember("a",loader)==2
