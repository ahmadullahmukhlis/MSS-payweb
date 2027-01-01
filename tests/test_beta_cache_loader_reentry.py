import pytest
from pyweb.services import Cache


def test_loader_cannot_overwrite_reentrant_write():
    cache = Cache()
    def loader(key):
        if key == "a":
            cache.put("b", "explicit")
        return "computed"
    with pytest.raises(RuntimeError, match="changed during load"):
        cache.remember_many(["a", "b"], loader)
    assert not cache.has("a")
    assert cache.get("b") == "explicit"
    assert cache.remember_many(["a"], lambda key: "ok") == {"a": "ok"}
