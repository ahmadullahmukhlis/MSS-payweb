import pytest
from pyweb.api_resource_links import resource_links

def test_https_links():
    assert resource_links({"self":"https://example.org/items"},https_only=True)["self"]["href"].startswith("https:")
    for url in ("http://example.org","https://example.org:0","https://example.org:"):
        with pytest.raises(ValueError):
            resource_links({"self":url},https_only=True)
