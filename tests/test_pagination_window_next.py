import pytest
from pyweb.pagination_window import PageWindow

def test_window():
    p=PageWindow(2,10,23)
    assert p.offset==10
    assert p.pages==3
    assert p.has_next
    assert p.has_previous
    assert p.bounds()==(10,20)

def test_invalid():
    with pytest.raises(ValueError): PageWindow(0,10,23)
