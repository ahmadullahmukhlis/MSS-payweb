import json
import pytest
from pyweb.config_safe_snapshot import load,save
from types import SimpleNamespace

def test_snapshot_schema(tmp_path):
    path=tmp_path/"settings.json"
    invalid=SimpleNamespace(name="",environment="test",debug=False,cors_origins=[])
    with pytest.raises(ValueError):save(invalid,path)
    path.write_text(json.dumps({"name":"","environment":"test","debug":False,"cors_origins":[]}))
    with pytest.raises(ValueError):load(path,database_url="sqlite://")
