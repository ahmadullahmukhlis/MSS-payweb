from pyweb.config import Settings

def test_cors_origins_preserve_order_and_remove_duplicates(monkeypatch):
    monkeypatch.setenv("APP_DEBUG","false")
    monkeypatch.setenv("CORS_ORIGINS"," https://one.example,https://two.example, https://one.example, ")
    assert Settings.load(env_file=None).cors_origins==("https://one.example","https://two.example")
