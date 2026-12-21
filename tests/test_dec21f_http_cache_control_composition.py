from pyweb.http_cache_control_policy import CacheControlPolicy

def test_with_age():
    p=CacheControlPolicy(max_age=60)
    assert p.with_age(10).header()=='private, max-age=10'

def test_public():
    p=CacheControlPolicy(max_age=60)
    assert p.public().header()=='public, max-age=60'

def test_without_storage():
    p=CacheControlPolicy(max_age=60)
    assert p.without_storage().header()=='no-store'

def test_revalidate():
    p=CacheControlPolicy(max_age=60)
    assert p.revalidate().header().endswith('must-revalidate')

def test_allows_storage():
    p=CacheControlPolicy(max_age=60)
    assert not p.allows_storage(shared=True)

def test_fresh():
    p=CacheControlPolicy(max_age=60)
    assert p.fresh(59) and not p.fresh(60)

def test_remaining():
    p=CacheControlPolicy(max_age=60)
    assert p.remaining(20)==40

def test_apply():
    p=CacheControlPolicy(max_age=60)
    assert p.apply(__import__('starlette.responses',fromlist=['Response']).Response()).headers['cache-control']=='private, max-age=60'

def test_as_dict():
    p=CacheControlPolicy(max_age=60)
    assert p.as_dict()['max_age']==60

def test_from_dict():
    p=CacheControlPolicy(max_age=60)
    assert CacheControlPolicy.from_dict(p.as_dict())==p
