import pytest
from pyweb import deployment_debug_mode_startup_guard as m
from types import SimpleNamespace
def app(debug=False,settings=False):
    return SimpleNamespace(debug=debug,settings=SimpleNamespace(debug=settings))

def test_parse_debug_flag():
    assert m.parse_debug_flag("0") is False

def test_environment_debug():
    with pytest.raises(ValueError):m.environment_debug({})

def test_debug_snapshot():
    assert m.debug_snapshot(app())=={"application":False,"settings":False}

def test_debug_conflicts():
    assert m.debug_conflicts(app(True),{"APP_DEBUG":"false"})==("application",)

def test_production_report():
    assert not m.production_report(app(),{"APP_DEBUG":"true"})["ready"]

def test_require_production():
    with pytest.raises(RuntimeError):m.require_production(app(True),{"APP_DEBUG":"0"})

def test_debug_changes():
    assert m.debug_changes(app(),app(True))==("application",)

def test_require_matching_flags():
    with pytest.raises(RuntimeError):m.require_matching_flags(app(True))

def test_ExplicitProductionDebugGuard():
    m.ExplicitProductionDebugGuard({"APP_DEBUG":"false"}).boot(app())

def test_fleet_debug_report():
    assert m.fleet_debug_report({"web":(app(),{"APP_DEBUG":"0"})})["ready"]
