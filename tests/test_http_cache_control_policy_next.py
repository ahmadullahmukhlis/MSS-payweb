import pytest
from pyweb.http_cache_control_policy import CacheControlPolicy

def test_policy():
    assert CacheControlPolicy().header() == "private"
    assert CacheControlPolicy(private=False, max_age=60).header() == "public, max-age=60"
    assert CacheControlPolicy(no_store=True, max_age=60).header() == "no-store"
    assert CacheControlPolicy(max_age=0, must_revalidate=True).header() == "private, max-age=0, must-revalidate"
    with pytest.raises(ValueError):
        CacheControlPolicy(max_age=-1)
