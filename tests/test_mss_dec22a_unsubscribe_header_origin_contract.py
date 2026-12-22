from pyweb import mail_list_unsubscribe as m
import pytest
url='https://example.com/unsubscribe?token=abc'
origins=['https://example.com']

def test_unsubscribe_origin_inventory():
    assert m.unsubscribe_origin_inventory(origins)==(('https','example.com',443),)

def test_unsubscribe_url_policy():
    assert m.unsubscribe_url_policy(url,origins,path_prefix='/unsubscribe')==url

def test_unsubscribe_header_policy():
    assert m.unsubscribe_header_policy(url,origins,one_click=True)['List-Unsubscribe-Post']=='List-Unsubscribe=One-Click'

def test_unsubscribe_read_pairs():
    assert m.unsubscribe_read_pairs(m.unsubscribe_headers(url).items())['url']==url

def test_unsubscribe_require_policy():
    assert m.unsubscribe_require_policy(m.unsubscribe_headers(url,one_click=True).items(),origins,one_click=True)['one_click']

def test_unsubscribe_message_apply():
    assert _message()['List-Unsubscribe']==f'<{url}>'

def test_unsubscribe_message_require():
    assert m.unsubscribe_message_require(_message(),origins)['url']==url

def test_unsubscribe_safe_report():
    assert m.unsubscribe_safe_report(m.unsubscribe_headers(url).items(),origins)=={'origin':('https','example.com',443),'one_click':False}

def test_unsubscribe_batch_headers():
    assert len(m.unsubscribe_batch_headers([url],origins))==1

def test_unsubscribe_origin_matches():
    assert m.unsubscribe_origin_matches(url,origins)

def _message():
    from email.message import EmailMessage
    return m.unsubscribe_message_apply(EmailMessage(),url,origins)
def test_duplicate_header():
    with pytest.raises(ValueError): m.unsubscribe_read_pairs([('List-Unsubscribe',f'<{url}>'),('list-unsubscribe',f'<{url}>')])
