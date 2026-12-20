import pytest
from pyweb.notification_delivery_fanout import fanout

def test_default_order():
    assert [r.channel for r in fanout({'a':lambda *a:None,'b':lambda *a:None},1,2)]==['a','b']

def test_selected_order():
    assert [r.channel for r in fanout({'a':lambda *a:None,'b':lambda *a:None},1,2,selected=['b','a'])]==['b','a']

def test_deduplicate():
    assert len(fanout({'a':lambda *a:None},1,2,selected=['a','a']))==1

def test_false_ack():
    assert not fanout({'a':lambda *a:False},1,2)[0].accepted

def test_none_ack():
    assert fanout({'a':lambda *a:None},1,2)[0].accepted

def test_exception_isolated():
    def fail(*a): raise OSError('private')
    r=fanout({'a':fail,'b':lambda *a:None},1,2)
    assert r[0].error_type=='OSError' and r[1].accepted

def test_no_partial_on_invalid():
    calls=[]
    with pytest.raises(ValueError): fanout({'a':lambda *a:calls.append(a)},1,2,selected=['a','b'])
    assert not calls

def test_scalar_rejected():
    with pytest.raises(ValueError): fanout({'a':lambda *a:None},1,2,selected='a')

def test_selection_budget():
    with pytest.raises(ValueError): fanout({'a':lambda *a:None},1,2,selected=['a']*65)

def test_empty_selection():
    assert fanout({'a':lambda *a:pytest.fail('send')},1,2,selected=[])==()
