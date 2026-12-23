import os

import pytest

from pyweb.config import Settings


def test_mapping():
    s = Settings.from_mapping({"APP_DEBUG": "1", "CORS_ORIGINS": "https://a.test,https://a.test"})
    assert s.debug and s.cors_origins == ("https://a.test",)


def test_sources(tmp_path):
    a, b = tmp_path / "a.env", tmp_path / "b.env"
    a.write_text("APP_NAME=first\nAPP_ENV=local\n")
    b.write_text("APP_NAME=second\n")
    before = dict(os.environ)
    assert Settings.from_sources(env_files=[a, b], environment={"APP_ENV": "testing"}) == Settings(name="second", environment="testing")
    assert dict(os.environ) == before


def test_overrides():
    s = Settings()
    assert s.with_overrides(debug=True).debug and not s.debug


def test_environment():
    assert Settings().is_environment("local", "testing")


def test_driver():
    assert Settings().database_driver() == "sqlite"


def test_redaction():
    s = Settings(database_url="postgresql://user:secret@host/db?token=secret")
    assert s.database_url_redacted() == "postgresql://[redacted]"


def test_cors():
    s = Settings(cors_origins=("https://a.test",))
    assert s.cors_allows("https://a.test") and not s.cors_allows("https://b.test")


def test_validation():
    with pytest.raises(ValueError):
        Settings(cors_origins=("https://a.test/path",)).validate()


def test_production():
    with pytest.raises(ValueError):
        Settings(environment="production", debug=True).assert_production_safe()
    assert Settings(environment="production").assert_production_safe()


def test_snapshot():
    s = Settings(database_url="postgresql://user:secret@host/db")
    assert "secret" not in str(s.public_snapshot())
    assert s.public_snapshot()["database_driver"] == "postgresql"
