import pytest
from pyweb import passport_machine_scope as m
from pyweb.passport_machine import MachineCredentials,MachineClient
from unittest.mock import Mock
@pytest.fixture
def credentials():
    service=Mock(spec=MachineCredentials);service.clients={'reader':MachineClient('a'*64,frozenset({'read','base'})),'writer':MachineClient('b'*64,frozenset({'write','base'}))};return service

def test_machine_scope_set(credentials):
    assert m.machine_scope_set(['base'])==frozenset({'base'})

def test_machine_policy_matrix(credentials):
    with pytest.raises(ValueError):m.machine_policy_matrix(credentials,{'reader':['write']})

def test_machine_common_scopes(credentials):
    assert m.machine_common_scopes(credentials,{'reader':['base','read'],'writer':['base','write']})==frozenset({'base'})

def test_machine_policy_catalog(credentials):
    assert m.machine_policy_catalog(credentials,{'reader':['read','base']})['reader']==('base','read')

def test_machine_principal_scopes(credentials):
    assert m.machine_principal_scopes(credentials,{'client_id':'reader','scopes':['read','write']})==frozenset({'read'})

def test_machine_policy_decision(credentials):
    assert not m.machine_policy_decision(credentials,{'client_id':'reader','scopes':['base']},{'reader':['read']})

def test_require_machine_policy_principal(credentials):
    with pytest.raises(m.HTTPException):m.require_machine_policy_principal(credentials,{'client_id':'reader','scopes':['base']},{'reader':['read']})

def test_require_machine_policy(credentials):
    credentials.require.return_value=lambda:None;guard=m.require_machine_policy(credentials,{'reader':['base','read']},base_scopes=['base']);assert guard({'client_id':'reader','scopes':['base','read']})['client_id']=='reader'

def test_machine_policy_changes(credentials):
    assert m.machine_policy_changes(credentials,{'reader':['base']},{'reader':['read']})['changed']==('reader',)

def test_restrict_machine_policy(credentials):
    assert list(m.restrict_machine_policy(credentials,{'reader':['read'],'writer':['write']},['writer']))==['writer']
