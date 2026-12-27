import os

import pytest

from pyweb.config import Settings


def test_load_isolated(tmp_path, monkeypatch):
    monkeypatch.delenv("APP_NAME", raising=False)
    path = tmp_path / ".env"
    path.write_text("APP_NAME=Temporary\n")
    assert Settings.load(env_file=path).name == "Temporary"
    assert "APP_NAME" not in os.environ


def test_load_validates_invalid_identity(monkeypatch):
    monkeypatch.setenv("APP_NAME", "")
    with pytest.raises(ValueError, match="identity"):
        Settings.load(env_file=None)


def test_invalid_source_path():
    with pytest.raises(ValueError, match="selection"):
        Settings.from_sources(env_files=[None], environment={})


def test_invalid_database_control_characters():
    with pytest.raises(ValueError, match="configuration"):
        Settings(database_url="sqlite:///test\n.db").validate()


def test_cors_wildcard_cannot_mix_origins():
    with pytest.raises(ValueError, match="Wildcard"):
        Settings(cors_origins=("*", "https://example.com")).validate()


def test_production_case_cannot_bypass_guard():
    with pytest.raises(ValueError, match="Unsafe"):
        Settings(environment="PRODUCTION", debug=True).assert_production_safe()
