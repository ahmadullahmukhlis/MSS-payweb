from pyweb.notification_delivery_fanout import Delivery

from pyweb.notification_delivery_fanout import delivery_inventory, delivery_documents, delivery_from_documents, delivery_acceptance_ratio, delivery_failed_by_type, delivery_retry_plan, delivery_merge_checked, delivery_retry_selected, delivery_required_status, delivery_report_checked

def test_delivery_inventory():
    d=Delivery('mail',True);f=Delivery('sms',False,'Rejected')
    assert delivery_inventory([d])==(d,)


def test_delivery_documents():
    d=Delivery('mail',True);f=Delivery('sms',False,'Rejected')
    assert delivery_documents([d])[0]['accepted']


def test_delivery_from_documents():
    d=Delivery('mail',True);f=Delivery('sms',False,'Rejected')
    assert delivery_from_documents(delivery_documents([d]))==(d,)


def test_delivery_acceptance_ratio():
    d=Delivery('mail',True);f=Delivery('sms',False,'Rejected')
    assert delivery_acceptance_ratio([d])==1


def test_delivery_failed_by_type():
    d=Delivery('mail',True);f=Delivery('sms',False,'Rejected')
    assert delivery_failed_by_type([f],['Rejected'])==('sms',)


def test_delivery_retry_plan():
    d=Delivery('mail',True);f=Delivery('sms',False,'Rejected')
    assert delivery_retry_plan([f],attempt=1,retry_types=['Rejected'])['retry']==('sms',)


def test_delivery_merge_checked():
    d=Delivery('mail',True);f=Delivery('sms',False,'Rejected')
    assert delivery_merge_checked([f],[Delivery('sms',True)])==(Delivery('sms',True),)


def test_delivery_retry_selected():
    d=Delivery('mail',True);f=Delivery('sms',False,'Rejected')
    assert delivery_retry_selected({'sms':lambda *v:True},1,{},[f],attempt=1,retry_types=['Rejected'])[0].accepted


def test_delivery_required_status():
    d=Delivery('mail',True);f=Delivery('sms',False,'Rejected')
    assert delivery_required_status([d],['mail'])['complete']


def test_delivery_report_checked():
    d=Delivery('mail',True);f=Delivery('sms',False,'Rejected')
    assert delivery_report_checked([d,f])['acceptance_ratio']==.5
