import pytest
from pyweb import pennant_snapshot as m
@pytest.fixture
def flags():return {'beta':True,'reports':False}

def test_validate_client_flags(flags):
    assert m.validate_client_flags(flags)==flags

def test_enabled_client_flags(flags):
    assert m.enabled_client_flags(flags)==('beta',)

def test_disabled_client_flags(flags):
    assert m.disabled_client_flags(flags)==('reports',)

def test_select_client_flags(flags):
    assert m.select_client_flags(flags,['reports'])=={'reports':False}

def test_client_flag_changes(flags):
    assert m.client_flag_changes(flags,{'beta':False,'reports':True})['enabled']==('reports',)

def test_client_flag_digest(flags):
    assert len(m.client_flag_digest(flags))==64

def test_client_flag_report(flags):
    assert m.client_flag_report(flags)['count']==2

def test_require_client_flag_contract(flags):
    with pytest.raises(ValueError):m.require_client_flag_contract(flags,{'beta':False})

def test_client_flag_document(flags):
    assert m.client_flag_document(flags)['features']==flags

def test_verify_client_flag_document(flags):
    assert m.verify_client_flag_document(m.client_flag_document(flags))==flags
