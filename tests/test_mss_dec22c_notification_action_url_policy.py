from pyweb import notification_action_links as m
import pytest
a=m.NotificationAction('Read','https://example.com/inbox/1')

def test_action_path():
    assert m.action_path(a)=='/inbox/1'

def test_action_require_path():
    assert m.action_require_path_prefix(a,['/inbox'])==a

def test_action_require_no_fragment():
    assert m.action_require_fragment_free(a)==a

def test_action_query_keys():
    assert m.action_checked_query_keys(a)==()

def test_action_require_query_keys():
    assert m.action_require_query_keys(a,[])==a

def test_action_checked_inventory():
    assert m.action_checked_inventory([a],['https://example.com'],prefixes=['/inbox'])==(a,)

def test_action_checked_payload():
    assert m.action_checked_payload({'id':1},[a],['https://example.com'],prefixes=['/inbox'])['actions']==[a.as_dict()]

def test_action_relabel_inventory():
    assert m.action_relabel_inventory([a],{'Read':'Open'})[0].label=='Open'

def test_action_origin_groups():
    assert m.action_origin_groups([a])=={'https://example.com':('Read',)}

def test_action_require_unique_urls():
    assert m.action_require_unique_urls([a])==(a,)

