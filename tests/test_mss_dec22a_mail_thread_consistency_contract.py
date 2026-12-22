from pyweb import mail_message_identifiers as m
from email.message import EmailMessage
import pytest
def msg(identifier,parent=None):
    v=EmailMessage();v['Message-ID']=identifier
    if parent: m.apply_reply_headers(v,parent)
    return v
a=msg('<a@example.com>');b=msg('<b@example.com>',a)
index=m.thread_index([a,b])

def test_thread_require_complete():
    assert m.thread_require_complete(index)==index

def test_thread_require_reference_chain():
    assert m.thread_require_reference_chain(index)==index

def test_thread_descendants():
    assert m.thread_descendants(index,'<a@example.com>')==('<b@example.com>',)

def test_thread_root_for():
    assert m.thread_root_for(index,'<b@example.com>')=='<a@example.com>'

def test_thread_group_roots():
    assert m.thread_group_roots(index)=={'<a@example.com>':('<a@example.com>','<b@example.com>')}

def test_thread_require_depth():
    assert m.thread_require_depth(index,1)==index

def test_thread_inventory_changes():
    assert m.thread_inventory_changes(m.thread_index([a]),index)['added']==('<b@example.com>',)

def test_thread_require_append_only():
    assert m.thread_require_append_only(m.thread_index([a]),index)['added']==('<b@example.com>',)

def test_thread_consistency_report():
    assert m.thread_consistency_report([a,b])=={'messages':2,'threads':1,'sizes':(2,)}

def test_thread_require_domain():
    assert m.thread_require_domain(index,['example.com'])==index

def test_missing_parent():
    with pytest.raises(ValueError): m.thread_require_complete(m.thread_index([b]))
