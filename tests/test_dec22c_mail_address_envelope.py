from pyweb.mail_address_envelope import *

def test_feature_1():
    assert canonical_idna_mailbox('User@EXAMPLE.COM')=='User@example.com'

def test_feature_2():
    assert idna_mailbox_domain('a@EXAMPLE.COM')=='example.com'

def test_feature_3():
    assert envelope_idna_canonical(MailEnvelope('a@x.com',('b@X.com','b@x.com'))).recipients==('b@x.com',)

def test_feature_4():
    assert domain_policy(['EXAMPLE.COM'])==frozenset({'example.com'})

def test_feature_5():
    assert envelope_domain_groups(MailEnvelope('a@x.com',('b@x.com','c@y.com')))=={'x.com':('b@x.com',),'y.com':('c@y.com',)}

def test_feature_6():
    assert envelope_require_idna_domains(MailEnvelope('a@x.com',('b@x.com',)),['x.com']).recipient_count()==1

def test_feature_7():
    assert len(envelope_domain_batches(MailEnvelope('a@x.com',('b@x.com','c@y.com'))))==2

def test_feature_8():
    assert envelope_sender_policy(MailEnvelope('a@x.com',('b@y.com',)),['x.com']).sender=='a@x.com'

def test_feature_9():
    assert envelope_delivery_report(MailEnvelope('a@x.com',('b@x.com',)))['domains']=={'x.com':1}

def test_feature_10():
    assert envelope_authorized_route(MailEnvelope('a@x.com',('b@x.com',)),actor=1,authorize=lambda *_:True,allowed=['x.com']).recipient_count()==1
