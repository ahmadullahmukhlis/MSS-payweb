import pytest
from pyweb.deployment_conditional_environment import verify_profile
P={'local':[],'prod':['DATABASE_URL']}

def test_selected():
    assert verify_profile({'DATABASE_URL':'x'},'prod',P)==('DATABASE_URL',)

def test_local():
    assert verify_profile({},'local',P)==()

def test_missing():
    with pytest.raises(RuntimeError): verify_profile({},'prod',P)

def test_common():
    assert verify_profile({'APP_KEY':'x'},'local',P,common=['APP_KEY'])==('APP_KEY',)

def test_overlap():
    assert verify_profile({'DATABASE_URL':'x'},'prod',P,common=['DATABASE_URL'])==('DATABASE_URL',)

def test_unknown():
    with pytest.raises(ValueError): verify_profile({},'unknown',P)

def test_blank():
    with pytest.raises(RuntimeError): verify_profile({'DATABASE_URL':' '},'prod',P)

def test_invalid_field():
    with pytest.raises(ValueError): verify_profile({},'local',{'local':['bad']})

def test_duplicate():
    with pytest.raises(ValueError): verify_profile({},'local',{'local':['A','A']})

def test_secret_not_reported():
    with pytest.raises(RuntimeError) as e: verify_profile({'APP_KEY':'private'},'prod',P,common=['APP_KEY'])
    assert 'private' not in str(e.value)
