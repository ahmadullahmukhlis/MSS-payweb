import pytest
from pyweb.http_link_pagination import pagination_links,page_link_header

def test_same_builder():
    url="https://example.com/items?tag=a&tag=b&page=9#old"
    assert pagination_links(url,2,4)==page_link_header(url,2,4)
    result=pagination_links(url,2,4)
    assert "tag=a&tag=b&page=3" in result and "#old" not in result

@pytest.mark.parametrize("url",["https://example.com:0/items","https://example.com:/items",
    "https://user@example.com/items","https://example.com/a b",
    "https://example.com/items?"+"&".join("a=1" for _ in range(1001))])
def test_invalid_legacy_urls(url):
    with pytest.raises(ValueError):
        pagination_links(url,1,2)

def test_page_budget():
    with pytest.raises(ValueError):
        pagination_links("https://example.com",1,2**31)
