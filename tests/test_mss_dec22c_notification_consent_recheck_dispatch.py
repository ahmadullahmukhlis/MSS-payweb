from pyweb import notification_preference_delivery as m
import pytest
channels={'mail':lambda *v:True,'sms':lambda *v:True}
requests=[{'recipient':'u','requested':['mail','sms'],'preferences':{'mail':True,'sms':True}}]
plans=m.recipient_delivery_plans(channels,requests)

def test_consent_plan_inventory():
    assert m.consent_plan_inventory(plans)==plans

def test_consent_plan_documents():
    assert m.consent_plan_documents(plans)['u']['selected']==('mail','sms')

def test_consent_plan_restore():
    assert m.consent_plan_restore(m.consent_plan_documents(plans))==plans

def test_consent_plan_digest():
    assert len(m.consent_plan_digest(plans))==64

def test_consent_plan_verify():
    assert m.consent_plan_verify(plans,m.consent_plan_digest(plans))==plans

def test_consent_plan_recheck():
    assert m.consent_plan_recheck(plans,channels,lambda k:{'mail':True})['u'].selected==('mail',)

def test_consent_revocations():
    assert m.consent_revocations(plans,m.consent_plan_recheck(plans,channels,lambda k:{'mail':True}))=={'u':('sms',)}

def test_consent_dispatch_rechecked():
    assert list(m.consent_dispatch_rechecked(channels,plans,lambda k:'hi',lambda k:{'mail':True},actor=1,authorize=lambda *v:True))==['u']

def test_consent_plan_require_unchanged():
    assert m.consent_plan_require_unchanged(plans,plans)==plans

def test_consent_plan_report():
    assert m.consent_plan_report(plans,m.consent_plan_recheck(plans,channels,lambda k:{}))['revoked_count']==2

