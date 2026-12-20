import pytest
from pyweb.api_link_header_pagination import pagination_links as links
U='https://example.test/items'

def test_first():
    assert 'rel="first"' in links(U,1,10,20)

def test_last():
    assert 'rel="next"' not in links(U,2,10,20)

def test_custom():
    assert 'p=1&size=10' in links(U,1,10,20,page_parameter='p',size_parameter='size')

def test_replace():
    assert 'p=99' not in links(U+'?p=99',1,10,20,page_parameter='p')

def test_preserve():
    assert 'x=&x=2' in links(U+'?x=&x=2',1,10,20)

def test_duplicate_names():
    with pytest.raises(ValueError):links(U,1,10,20,page_parameter='per_page')

def test_bad_name():
    with pytest.raises(ValueError):links(U,1,10,20,page_parameter='a b')

def test_bad_port():
    with pytest.raises(ValueError):links('https://example.test:99999/x',1,10,20)

def test_control():
    with pytest.raises(ValueError):links(U+chr(127),1,10,20)

def test_query_limit():
    with pytest.raises(ValueError):links(U+'?'+'&'.join('a=1' for _ in range(257)),1,10,20)
