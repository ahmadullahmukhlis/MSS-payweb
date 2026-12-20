import pytest
from pyweb.cache_ttl_jitter_policy import jittered_ttl

def test_scoped_jitter():
    result=jittered_ttl("key",100,10,namespace="orders")
    assert 90<=result<=110
    assert result==jittered_ttl("key",100,10,namespace="orders")
    with pytest.raises(ValueError):
        jittered_ttl("key",100,10,namespace="")
