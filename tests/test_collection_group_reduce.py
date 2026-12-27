import pytest
from pyweb.collections import collect

def test_group_reduce():
    rows = collect([{"group": "a", "amount": 2}, {"group": "b", "amount": 3}, {"group": "a", "amount": 4}])
    assert rows.group_reduce("group", lambda acc, row: acc + row["amount"], lambda: 0) == {"a": 6, "b": 3}
    assert rows.group_reduce("group", lambda acc, row: acc + [row["amount"]], list) == {"a": [2, 4], "b": [3]}
    assert collect().group_reduce(None, lambda a,b: a+b, lambda: 0) == {}

def test_group_budget():
    with pytest.raises(ValueError):
        collect([1,2]).group_reduce(None, lambda a,b: a+b, lambda: 0, max_groups=1)

def test_async_reducer_rejected():
    async def reduce(a,b):
        return a+b
    with pytest.raises(TypeError):
        collect([1]).group_reduce(None, reduce, lambda: 0)
