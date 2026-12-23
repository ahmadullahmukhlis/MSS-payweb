import pytest
from pyweb.config_toml_settings import load_settings_toml, parse_settings_toml


def test_profile_and_override(tmp_path, monkeypatch):
    monkeypatch.setenv("APP_NAME", "unrelated")
    path = tmp_path / "app.toml"
    path.write_text('''[app]
name = "base"
debug = true
cors_origins = ["https://example.test"]
[profiles.prod]
name = "production"
environment = "production"
debug = false
''')
    settings = load_settings_toml(path, profile="prod", environment={"APP_NAME": "MSS"})
    assert settings.name == "MSS" and not settings.debug
    assert settings.environment == "production"
    assert settings.cors_origins == ("https://example.test",)
    assert load_settings_toml(path).name == "base"


@pytest.mark.parametrize("raw", [
    b'[app]\ndebug = "false"',
    b'[app]\nunknown = true',
    b'[app]\nname = 5',
    b'[app]\ncors_origins = ["https://a.test,https://b.test"]',
    b'[app]\nname = "a"\nname = "b"',
    b'[app]\n[profiles.other]\nunknown = 1',
    b'[app]\nname = "\xff"',
    b'[other]\nname = "x"',
])
def test_invalid_config(raw):
    with pytest.raises(ValueError):
        parse_settings_toml(raw)


def test_production_guard():
    raw = b'[app]\nenvironment = "production"\ndebug = true'
    with pytest.raises(ValueError):
        parse_settings_toml(raw)
    assert parse_settings_toml(raw, production_safe=False).debug


def test_limits_and_unknown_profile(tmp_path):
    path = tmp_path / "config.toml"
    path.write_bytes(b'[app]\nname = "a"')
    with pytest.raises(ValueError):
        load_settings_toml(path, max_bytes=5)
    with pytest.raises(ValueError):
        load_settings_toml(path, profile="missing")
    with pytest.raises(ValueError):
        load_settings_toml(path, environment={"APP_DEBUG": False})
