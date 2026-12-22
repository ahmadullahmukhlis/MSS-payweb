from pyweb.mail_attachment_budget import *

def test_feature_1():
    assert attachment_scan_policy(lambda _:True)['count_limit']==20

def test_feature_2():
    assert attachment_scan_selection([Attachment('a',b'x')],attachment_scan_policy(lambda _:True))[0].filename=='a'

def test_feature_3():
    assert attachment_scan_results([Attachment('a',b'x')],attachment_scan_policy(lambda _:False))=={'a':False}

def test_feature_4():
    assert attachment_require_scan([Attachment('a',b'x')],attachment_scan_policy(lambda _:True))[0].content==b'x'

def test_feature_5():
    assert attachment_names(attachment_scan_attach(EmailMessage(),[Attachment('a',b'x')],attachment_scan_policy(lambda _:True)))==('a',)

def test_feature_6():
    assert attachment_scan_message(EmailMessage(),attachment_scan_policy(lambda _:False))=={}

def test_feature_7():
    assert attachment_scan_report([Attachment('a',b'x')],attachment_scan_policy(lambda _:False))['rejected']==('a',)

def test_feature_8():
    assert attachment_scan_authorized([Attachment('a',b'x')],attachment_scan_policy(lambda _:True),actor=1,authorize=lambda *_:True)[0].filename=='a'

def test_feature_9():
    assert len(attachment_scan_manifest([Attachment('a',b'x')],attachment_scan_policy(lambda _:True))['a'])==64

def test_feature_10():
    assert attachment_names(attachment_scan_confirm(EmailMessage(),[Attachment('a',b'x')],attachment_scan_policy(lambda _:True),attachment_digest_map([Attachment('a',b'x')])))==('a',)
