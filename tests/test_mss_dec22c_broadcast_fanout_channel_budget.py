from pyweb import broadcast_transaction_publish as m
import pytest
p=m.fanout_policy({'a':lambda v:True,'b':lambda v:True})
e=[('a',{'x':1}),('b',{'x':2})]

def test_fanout_group_channels():
    assert m.fanout_group_channels(e,p)['a']==({'x':1},)

def test_fanout_channel_bytes():
    assert m.fanout_channel_bytes(e,p)['a']==8

def test_fanout_require_byte_limits():
    assert len(m.fanout_require_byte_limits(e,p,{'a':8,'b':8}))==2

def test_fanout_select_channels():
    assert m.fanout_select_channels(e,p,['a'])==(e[0],)

def test_fanout_chunk_entries():
    assert m.fanout_chunk_entries(e,p,batch_size=1)==((e[0],),(e[1],))

def test_fanout_require_nonempty():
    assert len(m.fanout_require_nonempty(e,p))==2

def test_fanout_require_distinct():
    assert len(m.fanout_require_distinct(e,p))==2

def test_fanout_preview_authorized():
    assert m.fanout_preview_authorized(e,p,actor='u',authorize=lambda *a:True)['count']==2

def test_fanout_publish_budgeted():
    assert callable(m.fanout_publish_budgeted)

def test_fanout_remaining_budget():
    assert m.fanout_remaining_budget(e,p)['events']==98
