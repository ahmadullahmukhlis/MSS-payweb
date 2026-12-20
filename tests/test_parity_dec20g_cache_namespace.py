import pytest
from pyweb.cache_namespace import scoped_key

def test_namespace_budget():
    assert scoped_key("orders","1")!=scoped_key("orders","1",version=2)
    with pytest.raises(ValueError):scoped_key("x"*513)
    with pytest.raises(ValueError):scoped_key("orders",*["x"]*33)
