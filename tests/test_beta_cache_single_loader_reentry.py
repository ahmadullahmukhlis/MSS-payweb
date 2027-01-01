import pytest
from pyweb.services import Cache


@pytest.mark.parametrize("method", ["remember", "remember_forever"])
def test_single_loader_preserves_reentrant_write(method):
    cache = Cache()
    def loader():
        cache.put("key", "explicit")
        return "computed"
    with pytest.raises(RuntimeError, match="changed during load"):
        getattr(cache, method)("key", loader)
    assert cache.get("key") == "explicit"
    cache.forget("key")
    assert getattr(cache, method)("key", lambda: "ok") == "ok"
