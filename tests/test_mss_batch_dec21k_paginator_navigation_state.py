from pyweb.pagination_window import PageWindow

def test_is_first_page():
    assert PageWindow(1,5,12).is_first_page() is True

def test_is_last_page():
    assert PageWindow(3,5,12).is_last_page() is True

def test_has_items():
    assert PageWindow(3,5,12).has_items() is True

def test_remaining_items():
    assert PageWindow(2,5,12).remaining_items() == 2

def test_preceding_items():
    assert PageWindow(9,5,12).preceding_items() == 12

def test_with_page():
    assert PageWindow(1,5,12).with_page(2) == PageWindow(2,5,12)

def test_with_total():
    assert PageWindow(3,5,12).with_total(4) == PageWindow(1,5,4)

def test_next_window():
    assert PageWindow(1,5,12).next_window() == PageWindow(2,5,12)

def test_previous_window():
    assert PageWindow(3,5,12).previous_window() == PageWindow(2,5,12)

def test_metadata():
    assert PageWindow(3,5,12).metadata() == {'current_page':3,'per_page':5,'total':12,'last_page':3,'from':11,'to':12,'has_more_pages':False}
