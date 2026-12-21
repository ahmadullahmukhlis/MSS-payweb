from contextlib import contextmanager
from fastapi import HTTPException
class Auth:
    def __init__(self):self.db=self
    def current_user(self):return {'id':1}
    @contextmanager
    def transaction(self):yield object()
def _denied(fn):
    events=[];dep=fn(Auth(),lambda *a:False,events.append,action='edit')
    try:dep({'id':1})
    except HTTPException as error:return error.status_code==403 and len(events)==1
    return False

from pyweb.security_policy_denial_observer import denial_event, denial_event_validate, denial_event_record, denial_inventory, denial_action_counts, denial_user_counts, denial_public_report, denial_record_chain, denial_filter_actions, audited_policy_dependency

def test_denial_event():
    row={'user_id':1,'action':'edit','result':'denied'}
    assert denial_event(1,'edit')['result']=='denied'


def test_denial_event_validate():
    row={'user_id':1,'action':'edit','result':'denied'}
    assert denial_event_validate(row)==row


def test_denial_event_record():
    row={'user_id':1,'action':'edit','result':'denied'}
    assert denial_event_record(lambda v:None,1,'edit')


def test_denial_inventory():
    row={'user_id':1,'action':'edit','result':'denied'}
    assert denial_inventory([row])==(row,)


def test_denial_action_counts():
    row={'user_id':1,'action':'edit','result':'denied'}
    assert denial_action_counts([row])=={'edit':1}


def test_denial_user_counts():
    row={'user_id':1,'action':'edit','result':'denied'}
    assert denial_user_counts([row])=={1:1}


def test_denial_public_report():
    row={'user_id':1,'action':'edit','result':'denied'}
    assert denial_public_report([row])=={'count':1,'actions':{'edit':1},'distinct_users':1}


def test_denial_record_chain():
    row={'user_id':1,'action':'edit','result':'denied'}
    assert denial_record_chain(lambda v:None)(row)


def test_denial_filter_actions():
    row={'user_id':1,'action':'edit','result':'denied'}
    assert denial_filter_actions(lambda v:1,['edit'])(row)==1


def test_audited_policy_dependency():
    row={'user_id':1,'action':'edit','result':'denied'}
    assert _denied(audited_policy_dependency)
