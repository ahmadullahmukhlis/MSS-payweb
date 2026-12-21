from pyweb.pagination_window import PageWindow

def test_first_page():
    page=PageWindow(2,10,25)
    assert page.first_page() == 1

def test_last_page():
    page=PageWindow(2,10,25)
    assert page.last_page() == 3

def test_previous_page():
    page=PageWindow(2,10,25)
    assert page.previous_page() == 1

def test_next_page():
    page=PageWindow(2,10,25)
    assert page.next_page() == 3

def test_is_out_of_range():
    page=PageWindow(2,10,25)
    assert page.is_out_of_range() == False

def test_item_count():
    page=PageWindow(2,10,25)
    assert page.item_count() == 10

def test_clamped():
    page=PageWindow(2,10,25)
    assert page.clamped() == page

def test_page_for_item():
    page=PageWindow(2,10,25)
    assert page.page_for_item(21) == 3

def test_with_size():
    page=PageWindow(2,10,25)
    assert page.with_size(5) == PageWindow(3,5,25)

def test_nearby_pages():
    page=PageWindow(2,10,25)
    assert page.nearby_pages(1) == (1,2,3)
