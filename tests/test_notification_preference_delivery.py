import pytest
from pyweb.notification_preference_delivery import plan_delivery, deliver_preferred
def plan(requested, prefs, **kw):
    return plan_delivery(requested,prefs,{'mail':lambda *_:None,'sms':lambda *_:None},**kw)

def test_explicit_opt_in():
    assert plan(['mail'],{'mail':True}).selected==('mail',)

def test_default_deny():
    assert plan(['mail'],{}).suppressed==('mail',)

def test_opt_out():
    assert plan(['mail'],{'mail':False}).selected==()

def test_mandatory_override():
    assert plan(['mail'],{},mandatory=['mail']).selected==('mail',)

def test_deduplication():
    assert plan(['mail','mail'],{'mail':True}).selected==('mail',)

def test_requested_order():
    assert plan(['sms','mail'],{'mail':True,'sms':True}).selected==('sms','mail')

def test_unknown_channel():
    with pytest.raises(ValueError): plan(['push'],{})

def test_invalid_preference():
    with pytest.raises(ValueError): plan(['mail'],{'mail':1})

def test_unrequested_mandatory():
    with pytest.raises(ValueError): plan(['mail'],{},mandatory=['sms'])

def test_dispatch_selected_only():
    seen=[]
    p,out=deliver_preferred({'mail':lambda *a:seen.append(a),'sms':lambda *a:pytest.fail('suppressed')},'r','m',['mail','sms'],{'mail':True})
    assert seen==[('r','m')] and out[0].accepted
