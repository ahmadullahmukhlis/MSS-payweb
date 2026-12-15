from pyweb.config import Settings

def test_explicit_env_file_and_precedence(tmp_path,monkeypatch):
    for name in ("APP_NAME","APP_ENV","APP_DEBUG","DATABASE_URL","CORS_ORIGINS"):
        monkeypatch.delenv(name,raising=False)
    f=tmp_path/"custom.env"
    f.write_text("APP_NAME=FileName\nAPP_ENV=testing\nAPP_DEBUG=true\n")
    monkeypatch.setenv("APP_NAME","ProcessName")
    assert Settings.load(env_file=None).environment=="local"
    settings=Settings.load(env_file=f)
    assert settings.name=="ProcessName"
    assert settings.environment=="testing"
    assert settings.debug is True
    monkeypatch.delenv("APP_ENV",raising=False)
    monkeypatch.delenv("APP_DEBUG",raising=False)
