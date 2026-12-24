import pytest
from pyweb.config import Settings
from pyweb.config_runtime_validation import validate_production,production_issues,production_report,require_production

def settings(**changes):
    values={"environment":"production","database_url":"postgresql://localhost/app"}
    values.update(changes)
    return Settings(**values)

@pytest.mark.parametrize("url",["postgresql://localhost","postgresql:invalid","unknown://localhost/app"," postgresql://localhost/app"])
def test_invalid_database_consistent(url):
    value=settings(database_url=url)
    assert validate_production(value)
    assert not production_report(value)["ready"]
    assert "invalid_database" in production_issues(value)
    with pytest.raises(RuntimeError):require_production(value)

@pytest.mark.parametrize("origins",[("https://example.org","https://example.org:443"),("https://bad_host",),("https://example.org?",),None])
def test_invalid_origin_consistent(origins):
    value=settings(cors_origins=origins)
    assert validate_production(value)
    assert "invalid_origins" in production_issues(value)

def test_valid_and_debug_strict():
    assert validate_production(settings(cors_origins=("https://example.org:8443",)))==[]
    assert production_report(settings())["ready"]
    value=settings(debug=0)
    assert validate_production(value)
    assert not production_report(value)["ready"]
