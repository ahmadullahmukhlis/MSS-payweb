from pyweb import config_runtime_validation as m
from types import SimpleNamespace
import pytest
def settings(**changes):
    return SimpleNamespace(**{**{'environment':'production','debug':False,'database_url':'postgresql://user:pass@localhost/app','cors_origins':['https://example.com']},**changes})

def test_production_database_contract():
    assert m.production_database_contract(settings())['backend']=='postgresql'

def test_production_origin_contract():
    assert m.production_origin_contract(settings(),required=['https://example.com'])==('https://example.com',)

def test_production_release_issues():
    assert m.production_release_issues(settings(database_url='postgresql://host'))==('database',)

def test_production_release_report():
    assert m.production_release_report(settings())['ready']

def test_production_release_gate():
    assert m.production_release_gate(settings()).debug is False

def test_production_safe_inventory():
    assert 'pass' not in repr(m.production_safe_inventory(settings()))

def test_production_configuration_digest():
    assert len(m.production_configuration_digest(settings()))==64

def test_production_require_digest():
    assert m.production_require_digest(settings(),m.production_configuration_digest(settings())).debug is False

def test_production_inventory_changes():
    assert m.production_inventory_changes(settings(),settings(cors_origins=['https://other.com']))['origins']['added']==('https://other.com',)

def test_production_release_dependency():
    assert m.production_release_dependency(required_origins=['https://example.com'])(settings()).debug is False

def test_missing_database():
    with pytest.raises(RuntimeError): m.production_release_gate(settings(database_url='postgresql://host'))
