from pyweb.notification_delivery_summary import ChannelResult
from pyweb.notification_delivery_summary import validated_results,select_status,select_channel,retryable_channels,acceptance_ratio,delivery_complete,require_channels,delivery_documents,parse_delivery_documents,delivery_report

def test_validated_results():
    rows=(ChannelResult('mail','accepted'),ChannelResult('sms','failed'),ChannelResult('push','deferred'))
    assert validated_results(rows)==rows

def test_select_status():
    rows=(ChannelResult('mail','accepted'),ChannelResult('sms','failed'),ChannelResult('push','deferred'))
    assert select_status(rows,'failed')==rows[1:2]

def test_select_channel():
    rows=(ChannelResult('mail','accepted'),ChannelResult('sms','failed'),ChannelResult('push','deferred'))
    assert select_channel(rows,'mail')==rows[:1]

def test_retryable_channels():
    rows=(ChannelResult('mail','accepted'),ChannelResult('sms','failed'),ChannelResult('push','deferred'))
    assert retryable_channels(rows)==('sms','push')

def test_acceptance_ratio():
    rows=(ChannelResult('mail','accepted'),ChannelResult('sms','failed'),ChannelResult('push','deferred'))
    assert acceptance_ratio(rows)==1/3

def test_delivery_complete():
    rows=(ChannelResult('mail','accepted'),ChannelResult('sms','failed'),ChannelResult('push','deferred'))
    assert not delivery_complete(rows)

def test_require_channels():
    rows=(ChannelResult('mail','accepted'),ChannelResult('sms','failed'),ChannelResult('push','deferred'))
    assert require_channels(rows,['mail'])

def test_delivery_documents():
    rows=(ChannelResult('mail','accepted'),ChannelResult('sms','failed'),ChannelResult('push','deferred'))
    assert delivery_documents(rows)[0]=={'channel':'mail','status':'accepted'}

def test_parse_delivery_documents():
    rows=(ChannelResult('mail','accepted'),ChannelResult('sms','failed'),ChannelResult('push','deferred'))
    assert parse_delivery_documents(delivery_documents(rows))==rows

def test_delivery_report():
    rows=(ChannelResult('mail','accepted'),ChannelResult('sms','failed'),ChannelResult('push','deferred'))
    assert delivery_report(rows)['retryable']==('sms','push')
