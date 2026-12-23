from pyweb.pagination_window import *

def test_page_offsets():
    assert list(PageWindow(2,3,8).page_offsets())==[3,4,5]

def test_completion_fraction():
    assert PageWindow(2,3,8).completion_fraction()==.75

def test_relative_position():
    assert PageWindow(2,3,8).relative_position(5)==1

def test_absolute_position():
    assert PageWindow(2,3,8).absolute_position(1)==5

def test_pages_between():
    assert len(PageWindow(1,3,8).pages_between(1,3))==3

def test_item_interval_pages():
    assert PageWindow(1,3,8).item_interval_pages(2,7)==(1,3)

def test_window_overlaps():
    assert PageWindow(2,3,8).window_overlaps(PageWindow(1,4,8))

def test_window_intersection():
    assert PageWindow(2,3,8).window_intersection(PageWindow(1,4,8))==(4,4)

def test_pages_for_size_options():
    assert PageWindow(2,3,8).pages_for_size_options([2,4])[2].page==2

def test_slice_items():
    assert PageWindow(2,3,8).slice_items(range(8))==(3,4,5)
