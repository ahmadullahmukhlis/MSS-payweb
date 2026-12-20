import pytest
from pyweb.testing_broadcast_contract import broadcast_rows,assert_broadcast,assert_no_broadcast,assert_broadcast_count
class Bus:
    def __init__(self,n):self.rows=[{'id':i,'payload':i} for i in range(1,n+1)]
    def poll(self,channel,after=0,limit=100):return [r for r in self.rows if r['id']>after][:limit]

def test_empty():
    assert broadcast_rows(Bus(0),'a')==[]

def test_multi_page():
    assert len(broadcast_rows(Bus(102),'a'))==102

def test_late_match():
    assert assert_broadcast(Bus(102),'a',0,102)==102

def test_cursor():
    assert assert_broadcast(Bus(5),'a',3,4)==4

def test_missing():
    with pytest.raises(AssertionError):assert_broadcast(Bus(5),'a',0,9)

def test_zero():
    assert_no_broadcast(Bus(5),'a',5)

def test_count():
    assert len(assert_broadcast_count(Bus(3),'a',count=3))==3

def test_wrong_count():
    with pytest.raises(AssertionError):assert_broadcast_count(Bus(3),'a',count=2)

def test_budget():
    with pytest.raises(AssertionError):broadcast_rows(Bus(101),'a',max_pages=1)

def test_exact_page():
    assert len(broadcast_rows(Bus(100),'a',max_pages=1))==100
