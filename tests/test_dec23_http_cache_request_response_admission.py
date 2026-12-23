import pytest
from pyweb import http_cache_policy as c

def test_cache_admission():
    header="public, max-age=60, stale-if-error=30, stale-while-revalidate=10"
    assert c.cache_delta(header,"max-age")==60
    assert c.cache_stale_age(header,80)==20
    assert c.cache_can_serve_stale_on_error(header,80)
    assert not c.cache_can_serve_stale_on_error(header,100)
    assert c.cache_can_revalidate_in_background(header,65)
    assert not c.cache_can_revalidate_in_background(header,80)
    assert c.cache_request_no_store("no-store")
    assert c.cache_request_only_cached("only-if-cached")
    assert c.cache_request_requires_origin("no-cache")
    assert c.cache_request_accepts_fresh("min-fresh=5",header,50)
    assert not c.cache_request_accepts_fresh("max-age=10",header,50)
    assert c.cache_response_policy(header,20)=="fresh"
    assert c.cache_response_policy(header,65)=="stale-while-revalidate"
    assert c.cache_response_policy(header,80,origin_error=True)=="stale-if-error"
    assert c.cache_response_policy(header,100,request_header="only-if-cached")=="gateway-timeout"
    assert c.cache_vary_names("Accept, ACCEPT-LANGUAGE")==("accept","accept-language")
    with pytest.raises(ValueError): c.cache_delta("max-age=bad","max-age")
