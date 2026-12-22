from pyweb import testing_broadcast_contract as m
import pytest
class Bus:
    def __init__(self,n=105): self.rows=[{'id':i,'payload':{'n':i}} for i in range(1,n+1)]
    def poll(self,channel,*,after,limit): return [v for v in self.rows if v['id']>after][:limit]

def test_broadcast_complete_rows():
    assert len(m.broadcast_complete_rows(Bus(),'x'))==105

def test_broadcast_complete_payloads():
    assert m.broadcast_complete_payloads(Bus(),'x')[-1]=={'n':105}

def test_broadcast_complete_ids():
    assert m.broadcast_complete_ids(Bus(),'x')[-1]==105

def test_assert_complete_sequence():
    assert m.assert_complete_sequence(Bus(1),'x',[{'n':1}])==({'n':1},)

def test_assert_complete_absence():
    assert m.assert_complete_absence(Bus(),'x',lambda v:v['n']==106)

def test_broadcast_complete_checkpoint():
    assert m.broadcast_complete_checkpoint(Bus(),'x')==105

def test_broadcast_complete_matches():
    assert m.broadcast_complete_matches(Bus(),'x',lambda v:v['n']>100)==(101,102,103,104,105)

def test_assert_broadcast_match_count():
    assert m.assert_broadcast_match_count(Bus(),'x',lambda v:v['n']>100,5)[0]==101

def test_broadcast_channel_report():
    assert m.broadcast_channel_report(Bus(),'x')['count']==105

def test_broadcast_channels_report():
    assert m.broadcast_channels_report(Bus(1),['x'])['x']['count']==1

def test_page_limit_not_silent():
    with pytest.raises(AssertionError): m.broadcast_complete_rows(Bus(),'x',max_pages=1)
