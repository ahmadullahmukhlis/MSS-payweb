from pyweb.http_cache_policy import no_store_private,revalidate_cache,proxy_revalidate_cache,cache_max_age,cache_is_storable,cache_requires_revalidation,cache_remaining,cache_is_fresh,vary_merge,cache_report

def test_no_store_private():
    assert no_store_private()=='private, no-store'

def test_revalidate_cache():
    assert revalidate_cache(60)=='private, max-age=60, must-revalidate'

def test_proxy_revalidate_cache():
    assert proxy_revalidate_cache(30)=='public, max-age=30, proxy-revalidate'

def test_cache_max_age():
    assert cache_max_age('public, max-age=30, s-maxage=60',shared=True)==60

def test_cache_is_storable():
    assert not cache_is_storable('private, max-age=30',shared=True)

def test_cache_requires_revalidation():
    assert cache_requires_revalidation('public, s-maxage=60',shared=True)

def test_cache_remaining():
    assert cache_remaining('max-age=30',10)==20

def test_cache_is_fresh():
    assert cache_is_fresh('max-age=30',10) and not cache_is_fresh('no-cache, max-age=30',10)

def test_vary_merge():
    assert vary_merge('Accept-Encoding','Accept','accept')=='accept-encoding, accept'

def test_cache_report():
    assert cache_report('max-age=30',10)['fresh']
