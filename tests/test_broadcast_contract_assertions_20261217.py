import pytest
from pyweb import testing_broadcast_contract as m
class Bus:
    def __init__(self):self.rows=[{"id":1,"payload":{"x":1}},{"id":2,"payload":{"x":2}}]
    def poll(self,channel,*,after,limit):return [r for r in self.rows if r["id"]>after][:limit]

def test_broadcast_rows():
    assert len(m.broadcast_rows(Bus(),"c"))==2

def test_broadcast_payloads():
    assert m.broadcast_payloads(Bus(),"c")==({"x":1},{"x":2})

def test_broadcast_ids():
    assert m.broadcast_ids(Bus(),"c",1)==(2,)

def test_assert_broadcast_sequence():
    m.assert_broadcast_sequence(Bus(),"c",[{"x":1},{"x":2}])

def test_assert_broadcast_count():
    m.assert_broadcast_count(Bus(),"c",2)

def test_assert_broadcast_matches():
    assert m.assert_broadcast_matches(Bus(),"c",lambda p:p["x"]==2)==2

def test_assert_no_matching_broadcast():
    m.assert_no_matching_broadcast(Bus(),"c",lambda p:p["x"]==3)

def test_assert_broadcast_order():
    m.assert_broadcast_order(Bus(),"c",[{"x":2}])

def test_broadcast_checkpoint():
    assert m.broadcast_checkpoint(Bus(),"c")==2

def test_assert_unique_broadcast_ids():
    m.assert_unique_broadcast_ids(Bus(),"c")
