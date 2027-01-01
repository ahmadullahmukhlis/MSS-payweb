import pytest
from pyweb.services import Cache


def test_replace_many_forever():
    cache = Cache()
    cache.put("a", 1)
    assert cache.replace_many_forever({"a": None, "missing": 2}) == {"a": True, "missing": False}
    assert cache.has("a") and cache.get("a") is None
    assert cache.expiry_snapshot(["a"])["a"]["state"] == "persistent"
    with pytest.raises(ValueError):
        cache.replace_many_forever({"a": 3, "": 4})
    assert cache.get("a") is None
