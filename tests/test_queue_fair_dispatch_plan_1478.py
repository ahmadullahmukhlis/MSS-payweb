import pytest
from pyweb.queue_fair_dispatch_plan import dispatch_plan
def test_dispatch():
    assert dispatch_plan({},limit=5)==()
    assert dispatch_plan({"a":3,"b":2},limit=5)==("a","b","a","b","a")
    assert dispatch_plan({"a":0,"b":2},limit=5)==("b","b")
    assert dispatch_plan({"a":5},limit=0)==()
    assert dispatch_plan({"a":5},limit=2)==("a","a")
    with pytest.raises(ValueError): dispatch_plan({"a":-1},limit=2)
