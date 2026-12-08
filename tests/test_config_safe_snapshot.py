from pyweb.config import Settings
from pyweb.config_safe_snapshot import save,load

def test_snapshot(tmp_path):
    p=tmp_path/"config.json"
    save(Settings(name="App",database_url="postgresql://secret"),p)
    assert "secret" not in p.read_text()
    assert load(p,database_url="sqlite://").name=="App"
    assert load(p,database_url="sqlite://").database_url=="sqlite://"
