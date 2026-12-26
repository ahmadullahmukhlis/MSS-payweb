from pyweb.http_authenticated_cache_policy import cache_guard_headers,cache_guard_report

def test_accelerator_cache_headers_removed():
    rows=[(b"x-accel-expires",b"3600"),(b"Surrogate-Key",b"account"),(b"edge-cache-tag",b"user"),(b"content-type",b"application/json")]
    assert not cache_guard_report(rows)["protected"]
    guarded=cache_guard_headers(rows)
    assert cache_guard_report(guarded)["protected"]
    assert (b"content-type",b"application/json") in guarded
    assert all(k.lower() not in (b"x-accel-expires",b"surrogate-key",b"edge-cache-tag") for k,v in guarded)
