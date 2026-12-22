from pyweb.pagination_offset_contract import *

def test_page_count():
    assert page_count(PageWindow(21,2,10)) == 3


def test_page_offset():
    assert page_offset(PageWindow(21,2,10)) == 10


def test_page_limit():
    assert page_limit(PageWindow(21,3,10)) == 1


def test_page_first_item():
    assert page_first_item(PageWindow(21,2,10)) == 11


def test_page_last_item():
    assert page_last_item(PageWindow(21,3,10)) == 21


def test_page_has_next():
    assert page_has_next(PageWindow(21,2,10)) == True


def test_page_has_previous():
    assert page_has_previous(PageWindow(21,2,10)) == True


def test_page_clamp():
    assert page_clamp(PageWindow(21,9,10)) == 3


def test_page_range():
    assert page_range(PageWindow(100,5,10),1) == [4,5,6]


def test_page_metadata():
    assert page_metadata(PageWindow(21,3,10)) == {'total':21,'page':3,'size':10,'last_page':3,'from':21,'to':21}
