from starlette.responses import Response
from pyweb.http_link_pagination import page_url, page_relations, page_link_map, page_link_header, page_metadata, paginated_headers, apply_pagination_headers, page_window, page_navigation, page_slice

def test_page_url():
    assert page_url('https://example.com/items?sort=id&page=2',3)=='https://example.com/items?sort=id&page=3'


def test_page_relations():
    assert page_relations(2,3)=={'first':1,'prev':1,'next':3,'last':3}


def test_page_link_map():
    assert page_link_map('https://example.com/a',1,2)['next'].endswith('page=2')


def test_page_link_header():
    assert 'rel="next"' in page_link_header('https://example.com/a',1,2)


def test_page_metadata():
    assert page_metadata(21,10,3)['to']==21


def test_paginated_headers():
    assert paginated_headers('https://example.com/a',21,10)['X-Total-Count']=='21'


def test_apply_pagination_headers():
    assert apply_pagination_headers(Response(),'https://example.com/a',2,1).headers['x-total-count']=='2'


def test_page_window():
    assert page_window(2,10,radius=1)==(1,2,3)


def test_page_navigation():
    assert page_navigation('https://example.com/a',2,3)[1]['active']


def test_page_slice():
    assert page_slice([1,2,3],2,2)['data']==[3]
