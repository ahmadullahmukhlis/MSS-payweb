from pyweb import billing_subscription_freshness_gate as m
from unittest.mock import patch
import pytest
p={'a':{'statuses':['active'],'max_age':30},'b':{'statuses':['trialing'],'max_age':60}}

def test_entitlement_policy_inventory():
    assert m.entitlement_policy_inventory(p,now=100)['a']['statuses']==('active',)

def test_entitlement_policy_groups():
    assert len(m.entitlement_policy_groups(p,now=100))==2

def test_entitlement_policy_evaluate():
    assert _evaluate()=={'a':True,'b':True}

def test_entitlement_policy_authorized():
    assert _evaluate(True)=={'a':True,'b':True}

def test_entitlement_policy_require():
    assert _evaluate('require')['a']

def test_entitlement_policy_report():
    assert _evaluate('report')['eligible']==2

def test_entitlement_policy_changes():
    assert m.entitlement_policy_changes(p,p,now=100)['changed']==()

def test_entitlement_policy_restrict():
    assert m.entitlement_policy_restrict(p,{'a':p['a']},now=100)['a']['max_age']==30

def test_entitlement_policy_digest():
    assert len(m.entitlement_policy_digest(p,now=100))==64

def test_entitlement_policy_dependency():
    assert callable(m.entitlement_policy_dependency(None,lambda:1,lambda u:p,lambda *v:True))

def _evaluate(mode=False):
    with patch.object(m,'entitlement_batch',side_effect=lambda db,customers,**kw:dict.fromkeys(customers,True)):
        if mode=='require':return m.entitlement_policy_require(None,p,actor=1,authorize=lambda *v:True,now=100)
        if mode=='report':return m.entitlement_policy_report(None,p,actor=1,authorize=lambda *v:True,now=100)
        if mode:return m.entitlement_policy_authorized(None,p,actor=1,authorize=lambda *v:True,now=100)
        return m.entitlement_policy_evaluate(None,p,now=100)
