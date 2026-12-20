import pytest
from fastapi import HTTPException
from pyweb.auth_guards import AuthManager,CallbackGuard,Principal
from pyweb.auth_route_guard_registry import GuardProfiles
def registry():
    m=AuthManager().register('api',CallbackGuard(lambda r:Principal(1,{}) if r=='api' else None)).register('web',CallbackGuard(lambda r:Principal(2,{}) if r=='web' else None))
    return GuardProfiles(m,{'api':['api'],'both':['api','web']})

def test_required():
    assert registry().dependency('api')('api')=={'id':1}

def test_missing():
    with pytest.raises(HTTPException): registry().dependency('api')('none')

def test_optional():
    assert registry().dependency('api',mode='optional')('none') is None

def test_guest():
    assert registry().dependency('api',mode='guest')('none') is None

def test_guest_denied():
    with pytest.raises(HTTPException): registry().dependency('api',mode='guest')('api')

def test_ordered_fallback():
    assert registry().dependency('both')('web')=={'id':2}

def test_no_implicit_fallback():
    with pytest.raises(HTTPException): registry().dependency('api')('web')

def test_unknown_profile():
    with pytest.raises(ValueError): registry().dependency('other')

def test_invalid_mode():
    with pytest.raises(ValueError): registry().dependency('api',mode='unknown')

def test_unknown_guard():
    with pytest.raises(ValueError): GuardProfiles(AuthManager(),{'api':['api']})
