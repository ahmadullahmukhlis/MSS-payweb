from pyweb import auth_route_guard_registry as m
from unittest.mock import Mock
import pytest
def profiles():
    r=object.__new__(m.GuardProfiles);r.manager=Mock();r.manager.guards={'web':object(),'api':object()};r.profiles={'staff':('web','api')};return r
routes={'/a':{'profile':'staff','mode':'required'}}

def test_guard_route_policy():
    assert m.guard_named_route_policy(profiles(),routes)==routes

def test_guard_route_require_auth():
    assert m.guard_route_require_auth(profiles(),routes,['/a'])==('/a',)

def test_guard_route_report():
    assert m.guard_route_report(profiles(),routes)['/a']['guards']==('web','api')

def test_guard_route_mode_counts():
    assert m.guard_route_mode_counts(profiles(),routes)=={'required':1}

def test_guard_route_profile_usage():
    assert m.guard_route_profile_usage(profiles(),routes)=={'staff':('/a',)}

def test_guard_route_require_guard():
    assert m.guard_route_require_guard(profiles(),routes,'/a','web')['mode']=='required'

def test_guard_route_digest():
    assert len(m.guard_route_digest(profiles(),routes))==64

def test_guard_route_verify():
    assert m.guard_route_verify(profiles(),routes,m.guard_route_digest(profiles(),routes))==routes

def test_guard_route_changes():
    assert m.guard_route_changes(profiles(),routes,profiles(),routes)['changed']==()

def test_guard_route_release_gate():
    assert m.guard_route_release_gate(profiles(),routes,profiles(),routes)==routes

