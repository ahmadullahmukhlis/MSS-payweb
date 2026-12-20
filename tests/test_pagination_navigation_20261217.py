import pytest
from pyweb import pagination_links as m

def test_task_1():
    """Clamp out-of-range pages."""
    assert m.clamp_page(99,11,5)==3

def test_task_2():
    """Check whether a page exists."""
    assert not m.page_exists(4,11,5)

def test_task_3():
    """Count remaining records."""
    assert m.remaining_items(11,2,5)==1

def test_task_4():
    """Count preceding records."""
    assert m.preceding_items(11,3,5)==10

def test_task_5():
    """Resolve one-based item to page."""
    assert m.page_for_item(11,11,5)==3

def test_task_6():
    """Reject duplicate page query parameters."""
    with pytest.raises(ValueError):
        m.page_query_value([("page","2"),("page","3")])

def test_task_7():
    """Remove page query without losing filters."""
    assert m.without_page_query("/x?page=2&a=1")=="/x?a=1"

def test_task_8():
    """Build ellipsis navigation."""
    assert m.compact_page_numbers(5,10,1)==[1,None,4,5,6,None,10]

def test_task_9():
    """Build simple next/previous links."""
    assert m.simple_navigation("/x",2,False)=={"prev":"/x?page=1","next":None}

def test_task_10():
    """Read only one extra item to detect continuation."""
    assert m.bounded_page(iter(range(10)),3)==([0,1,2],True)
