import pytest
from pyweb.http_cache_policy import *

def test_parse_directives():
    assert parse_directives('public, max-age=30')=={'public':True,'max-age':'30'}

def test_age_seconds():
    assert age_seconds('30')==30

def test_public_cache():
    assert public_cache(30)=='public, max-age=30'

def test_private_cache():
    assert private_cache(0)=='private, max-age=0'

def test_no_store():
    assert no_store()=='no-store'

def test_no_cache():
    assert no_cache()=='no-cache'

def test_immutable_cache():
    assert immutable_cache(5).endswith('immutable')

def test_stale_while_revalidate():
    assert stale_while_revalidate(5,10).endswith('=10')

def test_stale_if_error():
    assert stale_if_error(5,9).endswith('=9')

def test_shared_cache():
    assert shared_cache(5,8).endswith('s-maxage=8')

def test_freshness_remaining():
    assert freshness_remaining(5,8)==0

def test_vary_header():
    assert vary_header('Accept','accept','Origin')=='accept, origin'
