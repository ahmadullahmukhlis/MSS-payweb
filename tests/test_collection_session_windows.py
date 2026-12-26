import pytest
from pyweb.collection_windows import session_windows

def test_sessions():
    rows = list(session_windows(iter([1, 3, 5, 9, 10]), lambda x:x, gap=2))
    assert rows == [
        {"start":1,"end":5,"duration":4,"count":3,"items":(1,3,5)},
        {"start":9,"end":10,"duration":1,"count":2,"items":(9,10)}
    ]

def test_empty_and_equal():
    assert list(session_windows([],lambda x:x,gap=0)) == []
    assert list(session_windows([1,1],lambda x:x,gap=0))[0]["count"] == 2

@pytest.mark.parametrize("items,options", [
    ([2,1],{"gap":1}), ([float("nan")],{"gap":1}), ([True],{"gap":1}),
    ([1,2],{"gap":1,"maximum_window":1}), ([1,2],{"gap":1,"maximum_items":1}),
    ([1],{"gap":-1})
])
def test_invalid(items,options):
    with pytest.raises(ValueError):
        list(session_windows(items,lambda x:x,**options))
