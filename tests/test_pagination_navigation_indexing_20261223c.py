import pytest
from pyweb import api_link_header_pagination as m

def test_page_for_offset():
    assert m.page_for_offset(15,10,100)==2

def test_page_range():
    assert m.page_range(3,10,23)==(20,23)

def test_page_neighbors():
    assert m.page_neighbors(3,10,100,radius=1)==(2,3,4)

def test_page_resize():
    assert m.page_resize(3,10,100,25)==1

def test_page_is_first():
    assert m.page_is_first(1,10,0)

def test_page_is_last():
    assert m.page_is_last(3,10,21)

def test_page_indexed_data():
    assert m.page_indexed_data(['x'],2,1,2)==[{'position':2,'value':'x'}]

def test_page_progress():
    assert m.page_progress(2,10,100)==.2

def test_page_navigation_window():
    assert m.page_navigation_window('https://example.test/items',2,10,30)[1]['current']

def test_page_link_document():
    assert m.page_link_document([],'https://example.test/items',1,10,0)['links']['next'] is None
