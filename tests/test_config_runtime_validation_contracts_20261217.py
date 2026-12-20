import pytest
from pyweb.config import Settings
from pyweb.config_runtime_validation import validate_production

@pytest.mark.parametrize("origin", ["https://example.com:99999","https://example.com:","https://@example.com","https://example.com?","https://example.com#","https://exa mple.com","https://example.com\\bad"])
def test_invalid_production_origin(origin):
    s=Settings(environment="production",database_url="postgresql://db/app",cors_origins=(origin,))
    assert "Invalid production CORS origin" in validate_production(s)

@pytest.mark.parametrize("url", ["  ", " SQLite:///test.db"])
def test_invalid_production_db(url):
    assert "Configure a production database" in validate_production(Settings(environment="prod",database_url=url))

def test_valid_production_settings():
    s=Settings(environment="production",database_url="postgresql://db/app",cors_origins=("https://example.com:443",))
    assert validate_production(s)==[]
