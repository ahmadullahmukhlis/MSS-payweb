import pytest
from pyweb import inertia_pagination_prop_contract as m
def page():return m.page_payload([1,2],page=2,per_page=2,total=5)

def test_validate_payload():
    with pytest.raises(ValueError):m.validate_payload({**page(),"last_page":4})

def test_page_offset():
    assert m.page_offset(page())==2

def test_item_bounds():
    assert m.item_bounds(page())==(3,4)

def test_previous_page():
    assert m.previous_page(page())==1

def test_next_page():
    assert m.next_page(page())==3

def test_page_window():
    assert m.page_window(page(),radius=1)==(1,2,3)

def test_navigation_payload():
    assert m.navigation_payload(page())["next"]==3

def test_map_items():
    assert m.map_items(page(),lambda n:n*2)["data"]==[2,4]

def test_require_full_page():
    with pytest.raises(ValueError):m.require_full_page({**page(),"data":[1]})

def test_page_report():
    assert m.page_report(page())["bounds"]==(3,4)
