import pytest
from pyweb.config import Settings
from pyweb.config_runtime_validation import validate_production
def check(**kw):
    opts=dict(environment='production',database_url='postgresql://localhost/app');opts.update(kw)
    return validate_production(Settings(**opts))

def test_valid():
    assert check()==[]

def test_local():
    assert check(environment='local',debug=True)==[]

def test_debug():
    assert check(debug=True)==['Debug must be disabled']

def test_sqlite_driver():
    assert check(database_url='sqlite+pysqlite:///app.db')

def test_invalid_url():
    assert check(database_url='not a URL')

def test_missing_database():
    assert check(database_url='postgresql://localhost')

def test_https_port():
    assert check(cors_origins=('https://example.test:8443',))==[]

def test_invalid_port():
    assert check(cors_origins=('https://example.test:99999',))

def test_empty_userinfo():
    assert check(cors_origins=('https://@example.test',))

def test_control_origin():
    assert check(cors_origins=('https://example.test\n',))
