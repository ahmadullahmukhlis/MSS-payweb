import pytest
from pyweb.authorization_named_action_registry import ActionPolicy,NamedActions
YES=lambda *a,**k: True
NO=lambda *a,**k: False
def reg(*allow,deny=(),mode='all'): return NamedActions({'edit':ActionPolicy(allow,deny,mode)})

def test_all_permit():
    assert reg(YES,YES).permits('edit',1)

def test_all_denial():
    assert not reg(YES,NO).permits('edit',1)

def test_any_mode():
    assert reg(YES,NO,mode='any').permits('edit',1)

def test_deny_override():
    assert not reg(YES,deny=(YES,)).permits('edit',1)

def test_nonboolean_deny_fails_closed():
    assert not reg(YES,deny=(lambda *_:None,)).permits('edit',1)

def test_no_denial():
    assert reg(YES,deny=(NO,)).permits('edit',1)

def test_guest():
    assert not reg(YES).permits('edit',None)

def test_unknown():
    assert not reg(YES).permits('other',1)

def test_require():
    with pytest.raises(PermissionError): reg(NO).require('edit',1)

def test_resource_forwarded():
    assert reg(lambda u,r:u==r).permits('edit',1,1)
