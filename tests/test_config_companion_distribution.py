import importlib
from pathlib import Path
import pytest
@pytest.fixture
def pkg(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/"packages/config/src"))
    return importlib.import_module("mss_pyweb_config")
def test_match(pkg):assert pkg.check_config(pkg.Config({"app":{"name":"Shop"}}),{"app.name":str})["ready"]
def test_missing(pkg):assert pkg.check_config(pkg.Config({}),{"app.name":str})["missing"]==["app.name"]
def test_type(pkg):assert pkg.check_config(pkg.Config({"x":True}),{"x":int})["invalid"]==["x"]
def test_null(pkg):assert pkg.check_config(pkg.Config({"x":None}),{"x":type(None)})["ready"]
def test_empty(pkg):assert pkg.check_config(pkg.Config({}),{})["ready"]
def test_secret(pkg):assert "secret-value" not in str(pkg.check_config(pkg.Config({"x":"secret-value"}),{"x":int}))
def test_marker(pkg):assert pkg.check_config(pkg.Config({"x":{"__missing__":1}}),{"x":dict})["ready"]
@pytest.mark.parametrize("requirements",[{"x":object},{"a..b":str},[]])
def test_invalid(pkg,requirements):
    with pytest.raises(ValueError):pkg.check_config(pkg.Config({}),requirements)
