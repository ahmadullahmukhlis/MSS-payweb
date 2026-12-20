import pytest
from pyweb.http_link_pagination import pagination_links

def test_links():
    assert 'rel="prev"' not in pagination_links("https://example.org/items",1,3)
    assert 'page=2>; rel="next"' in pagination_links("https://example.org/items",1,3)
    assert 'rel="next"' not in pagination_links("https://example.org/items",3,3)
    assert 'q=x&page=1>; rel="first"' in pagination_links("https://example.org/items?page=9&q=x",2,3)
    with pytest.raises(ValueError): pagination_links("https://example.org/items",4,3)
