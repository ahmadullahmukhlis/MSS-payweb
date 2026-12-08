from pyweb.api_link_header_pagination import pagination_links

def test_links():
    result=pagination_links("https://example.org/items?q=hello&page=9",2,10,30)
    assert 'page=3&per_page=10>; rel="next"' in result
    assert 'page=1&per_page=10>; rel="prev"' in result
    assert "q=hello" in result and "page=9" not in result
