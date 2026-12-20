import pytest
from pyweb.cache_ttl_jitter_policy import jittered_ttl
def test_ttl():
    assert jittered_ttl("a",10,0)==10
    assert 5<=jittered_ttl("a",10,5)<=15
    assert jittered_ttl("a",10,5)==jittered_ttl("a",10,5)
    with pytest.raises(ValueError): jittered_ttl("a",10,10)
    with pytest.raises(ValueError): jittered_ttl("",10,1)
