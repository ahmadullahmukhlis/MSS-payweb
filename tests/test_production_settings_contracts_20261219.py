import pytest
from pyweb import config_runtime_validation as m
from types import SimpleNamespace
def settings(**kw):
    return SimpleNamespace(**({"environment":"production","debug":False,"database_url":"postgresql://localhost/db","cors_origins":["https://example.com"]}|kw))

def test_is_production():
    assert m.is_production(settings())

def test_canonical_origin():
    assert m.canonical_origin("https://EXAMPLE.com:443/")=="https://example.com"

def test_validate_origins():
    with pytest.raises(ValueError):m.validate_origins(["https://example.com","https://EXAMPLE.com/"])

def test_database_scheme():
    assert m.database_scheme(settings())=="postgresql"

def test_production_issues():
    assert m.production_issues(settings(debug=True))==("debug_enabled",)

def test_production_report():
    assert m.production_report(settings())["ready"]

def test_require_production():
    with pytest.raises(RuntimeError):m.require_production(settings(environment="dev"))

def test_origin_changes():
    assert m.origin_changes([],["https://example.com"])["added"]==("https://example.com",)

def test_settings_readiness():
    assert not m.settings_readiness(settings(debug=True))

def test_StrictProductionProvider():
    with pytest.raises(RuntimeError):m.StrictProductionProvider().boot(SimpleNamespace(settings=settings(debug=True)))
