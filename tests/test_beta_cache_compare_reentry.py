import pytest
from pyweb.services import Cache


@pytest.mark.parametrize("operation", ["compare_and_swap", "compare_and_delete", "compare_and_swap_many", "compare_and_delete_many"])
def test_conditional_mutation_does_not_overwrite_reentrant_update(operation):
    cache = Cache()
    class Value:
        def __ne__(self, other):
            cache.put("key", "replacement")
            return False
    cache.put("key", Value())
    expected = Value()
    args = {
        "compare_and_swap": ("key", expected, "new"),
        "compare_and_delete": ("key", expected),
        "compare_and_swap_many": ({"key": (expected, "new")},),
        "compare_and_delete_many": ({"key": expected},),
    }
    assert getattr(cache, operation)(*args[operation]) is False
    assert cache.get("key") == "replacement"
