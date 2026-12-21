from pyweb import pagination_links as m
import pytest

def test_parse_page_query():
    assert m.parse_page_query([('page','2'),('per_page','10')])==(2,10)

def test_parse_cursor_query():
    assert m.parse_cursor_query([('cursor','abc'),('per_page','5')])==('abc',5)

def test_page_item_count():
    assert m.page_item_count(12,3,5)==2

def test_page_has_more():
    assert m.page_has_more(2,12,5)

def test_page_has_previous():
    assert m.page_has_previous(2,12,5)

def test_page_for_offset():
    assert m.page_for_offset(5,12,5)==2

def test_page_at_size():
    assert m.page_at_size(3,12,5,10)==2

def test_page_link_header():
    assert '</items?page=2>; rel="next"' in m.page_link_header('/items',1,12,5)

def test_page_size_links():
    assert m.page_size_links('/items?page=3',[10,20])=={10:'/items?per_page=10',20:'/items?per_page=20'}

def test_simple_paginated_resource():
    assert m.simple_paginated_resource([1,2,3],1,2,'/items',str)['data']==['1','2']

def test_query_duplicates():
    with pytest.raises(ValueError): m.parse_page_query([('page','1'),('page','2')])
    with pytest.raises(ValueError): m.parse_cursor_query([('cursor','x'),('cursor','y')])
