import pytest
from pyweb import database_server_version_diagnostics as m
from unittest.mock import patch
def info():return {"dialect":"postgresql","driver":"psycopg","version":[16,2]}

def test_numeric_version():
    with pytest.raises(ValueError):
        m.numeric_version([True])

def test_compare_versions():
    assert m.compare_versions([16],[16,0])==0

def test_version_at_least():
    assert m.version_at_least(info(),[16])

def test_version_below():
    assert m.version_below(info(),[17])

def test_version_in_range():
    assert m.version_in_range(info(),[15],[17])

def test_require_dialect():
    with pytest.raises(RuntimeError):
        m.require_dialect(info(),"sqlite")

def test_version_string():
    assert m.version_string(info())=="16.2"

def test_compatibility_report():
    assert m.compatibility_report(info(),dialect="postgresql",minimum=[16])["compatible"]

def test_database_compatibility():
    with patch.object(m,"server_version",return_value=info()):assert m.database_compatibility(None,dialect="sqlite",minimum=[3])["compatible"] is False

def test_require_compatible_database():
    with patch.object(m,"server_version",return_value=info()),pytest.raises(RuntimeError):m.require_compatible_database(None,dialect="postgresql",minimum=[17])
