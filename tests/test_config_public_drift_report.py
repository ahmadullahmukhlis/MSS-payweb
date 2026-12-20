import pytest
from pyweb.config import Settings
from pyweb.config_public_drift_report import public_drift

def test_equal_settings():
    assert public_drift(Settings(),Settings()).ready

def test_name_change():
    assert public_drift(Settings(),Settings(name='New')).changed==('name',)

def test_environment_critical():
    assert not public_drift(Settings(),Settings(environment='production')).ready

def test_debug_critical():
    assert public_drift(Settings(),Settings(debug=True)).critical==('debug',)

def test_cors_order():
    assert public_drift(Settings(cors_origins=('a','b')),Settings(cors_origins=('b','a'))).changed==()

def test_cors_drift():
    assert public_drift(Settings(),Settings(cors_origins=('a',))).changed==('cors_origins',)

def test_database_ignored():
    assert public_drift(Settings(database_url='secret1'),Settings(database_url='secret2')).changed==()

def test_secret_field_denied():
    with pytest.raises(ValueError): public_drift(Settings(),Settings(),fields=['database_url'],critical=[])

def test_custom_critical():
    assert not public_drift(Settings(),Settings(name='x'),critical=['name']).ready

def test_field_order():
    assert public_drift(Settings(),Settings(debug=True,name='x'),fields=['debug','name'],critical=['debug']).changed==('debug','name')
