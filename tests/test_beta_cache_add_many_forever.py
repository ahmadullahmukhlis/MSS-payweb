import pytest
from pyweb.services import Cache


def test_add_many_forever():
    cache = Cache()
    cache.put("live", None)
    assert cache.add_many_forever({"live": 1, "new": 2}) == {"live": False, "new": True}
    assert cache.has("live") and cache.get("live") is None
    assert cache.expiry_snapshot(["new"])["new"]["state"] == "persistent"
    with pytest.raises(ValueError):
        cache.add_many_forever({"other": 1, "": 2})
    assert not cache.has("other")
