import pytest
from unittest.mock import Mock
import httpx
from pyweb import ai_failover as m
@pytest.fixture
def providers():return [('primary',Mock(complete=lambda messages:'ok')),('backup',Mock(complete=lambda messages:'backup'))]
MSG=[{'role':'user','content':'hello'}]

def test_failover_providers(providers):
    assert tuple(m.failover_providers(providers))==('primary','backup')

def test_failover_messages(providers):
    assert m.failover_messages(MSG)==MSG

def test_failover_selection(providers):
    assert m.failover_selection(providers,['backup'])[0][0]=='backup'

def test_failover_authorized_names(providers):
    assert m.failover_authorized_names(providers,lambda n:n=='backup')==('backup',)

def test_failover_retryable(providers):
    assert m.failover_retryable(httpx.ConnectError('offline'))

def test_failover_policy(providers):
    with pytest.raises(ValueError):m.failover_policy(max_attempts=4)

def test_failover_attempt_plan(providers):
    assert m.failover_attempt_plan(providers,MSG,lambda n:True,max_attempts=1)==('primary',)

def test_complete_with_report(providers):
    providers[0][1].complete=Mock(side_effect=httpx.ConnectError('private'));r=m.complete_with_report(providers,MSG,authorize=lambda n:True);assert r['provider']=='backup' and len(r['attempts'])==2

def test_complete_selected(providers):
    assert m.complete_selected(providers,MSG,['backup'],authorize=lambda n:True)['answer']=='backup'

def test_failover_public_report(providers):
    r=m.complete_with_report(providers,MSG,authorize=lambda n:True);assert 'answer' not in m.failover_public_report(r)
