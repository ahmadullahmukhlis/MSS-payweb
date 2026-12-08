import pytest
from pyweb.config import Settings
from pyweb.core import Application
from pyweb.config_runtime_validation import ProductionSettingsProvider,validate_production

def test_production():
    bad=Settings(environment="production",debug=True,cors_origins=("*",))
    assert len(validate_production(bad))==3
    with pytest.raises(RuntimeError):Application(settings=bad,providers=[ProductionSettingsProvider()])
    good=Settings(environment="production",database_url="postgresql://localhost/app",cors_origins=("https://app.example.org",))
    assert validate_production(good)==[]
    assert validate_production(Settings())==[]
