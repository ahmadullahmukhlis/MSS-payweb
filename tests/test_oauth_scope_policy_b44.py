import pytest
from pyweb.oauth_scope_policy import ScopePolicy
P=ScopePolicy(['read','write'],defaults=['read'])

def test_default():
    assert P.request()==frozenset(['read'])

def test_deduplication():
    assert P.parse('read read')==frozenset(['read'])

def test_explicit_empty():
    assert P.request('')==frozenset()

def test_canonical_consent():
    assert P.consent('write read','write read')=='read write'

def test_escalation():
    with pytest.raises(PermissionError): P.consent('read','write')

def test_unconfigured_granted():
    assert not P.permits('read admin','read')

def test_text_budget():
    with pytest.raises(ValueError): P.parse(' '*8101)

def test_control_space():
    with pytest.raises(ValueError): P.parse('read\nwrite')

def test_mapping_rejected():
    with pytest.raises(ValueError): P.parse({'read':True})

def test_iterator_budget():
    from itertools import repeat
    with pytest.raises(ValueError): P.parse(repeat('read'))
