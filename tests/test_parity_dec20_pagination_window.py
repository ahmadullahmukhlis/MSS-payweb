from pyweb.pagination_window import PageWindow

def test_item_range():
    assert PageWindow(2, 10, 15).item_range() == (11, 15)
    assert PageWindow(3, 10, 15).item_range() is None
    assert PageWindow(1, 10, 0).item_range() is None
