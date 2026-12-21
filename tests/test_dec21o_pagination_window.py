import pytest
from pyweb.pagination_window import PageWindow as P
def test_contains(): assert P(2,3,7).contains_item(4) and not P(2,3,7).contains_item(3)
def test_positions(): assert list(P(3,3,7).item_positions()) == [7]
def test_first(): assert P(3,3,7).first_window().page == 1
def test_last(): assert P(1,3,7).last_window().page == 3 and P(1,3,0).last_window().page == 1
def test_jump(): assert P(2,3,7).jump(5).page == 3 and P(2,3,7).jump(-5).page == 1
def test_for_item(): assert P(1,3,7).window_for_item(7).page == 3
def test_full(): assert P(2,3,7).is_full() and not P(3,3,7).is_full()
def test_remaining(): assert P(2,3,7).remaining_pages() == 1
def test_links(): assert P(2,3,7).page_links(radius=1) == ({"page":1,"current":False},{"page":2,"current":True},{"page":3,"current":False})
def test_validate_items():
    assert P(3,3,7).validate_items([1]) == (1,)
    with pytest.raises(ValueError): P(3,3,7).validate_items([1,2])
