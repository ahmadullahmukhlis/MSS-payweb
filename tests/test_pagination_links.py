import pytest
from pyweb.pagination_links import *

def test_page_url():
    assert page_url('/x?a=1&page=2',3)=='/x?a=1&page=3'

def test_page_count():
    assert page_count(21,10)==3

def test_page_offset():
    assert page_offset(3,10)==20

def test_item_bounds():
    assert item_bounds(21,3,10)==(21,21)

def test_previous_page():
    assert previous_page(1) is None

def test_next_page():
    assert next_page(2,21,10)==3

def test_page_window():
    assert page_window(5,10,1)==[4,5,6]

def test_numbered_links():
    assert numbered_links('/x',2,3)[1]['active']

def test_pagination_meta():
    assert pagination_meta(0,1,10)['from'] is None

def test_navigation_links():
    assert navigation_links('/x',1,20,10)['next']=='/x?page=2'

def test_link_header():
    assert link_header({'next':'/x?page=2'})=='</x?page=2>; rel="next"'

def test_paginated_resource():
    assert paginated_resource([2],1,1,10,'/x',str)['data']==['2']
