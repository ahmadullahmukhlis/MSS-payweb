import pytest
from pyweb import core_provider_dependency_order as m
class Database: pass
class Cache: pass
class Service: requires=(Database,Cache)
class API: requires=(Service,)
@pytest.fixture
def providers():return [API(),Service(),Cache(),Database()]

def test_provider_types(providers):
    assert m.provider_types(providers)[-1] is API

def test_provider_blockers(providers):
    assert m.provider_blockers(providers,[Database])[Service]==(Cache,)

def test_provider_transitive_dependents(providers):
    assert m.provider_transitive_dependents(providers,Database)==(Service,API)

def test_provider_stop_subset(providers):
    assert tuple(type(p) for p in m.provider_stop_subset(providers,[Database]))==(API,Service,Database)

def test_provider_shutdown_ready(providers):
    assert tuple(type(p) for p in m.provider_shutdown_ready(providers,[Database,Cache,Service]))==(Service,)

def test_provider_startup_progress(providers):
    assert m.provider_startup_progress(providers,[Database])['ready']==(Cache,)

def test_provider_require_started(providers):
    with pytest.raises(RuntimeError):m.provider_require_started(providers,[Database],[API])

def test_provider_restart_plan(providers):
    r=m.provider_restart_plan(providers,[Database],[Database,Cache,Service]);assert tuple(type(p) for p in r['start'])==(Database,Service)

def test_provider_validate_start_sequence(providers):
    with pytest.raises(ValueError):m.provider_validate_start_sequence(providers,[API])

def test_provider_validate_stop_sequence(providers):
    assert m.provider_validate_stop_sequence(providers,[Database,Cache,Service],[Service])==(Database,Cache)
