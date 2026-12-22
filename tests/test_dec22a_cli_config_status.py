import json,pytest
from pyweb.cli_config_status import *
def test_inventory(tmp_path):
    (tmp_path/"config").mkdir();(tmp_path/"config"/"a.json").write_text("{}");assert config_cache_source_inventory(tmp_path)["a.json"]["size_bytes"]==2
def test_changes():assert config_cache_source_changes({},{"a":{}})["added"]==("a",)
def test_digest(tmp_path):assert len(config_cache_source_digest(tmp_path))==64
def test_policy():
    with pytest.raises(ValueError):config_cache_metadata_policy(max_bytes=0)
def test_issues():assert config_cache_metadata_issues({"status":"uncached"})==("missing",)
def test_report(tmp_path):assert config_cache_release_report(tmp_path,required=False)["ready"]
def test_require(tmp_path):
    with pytest.raises(RuntimeError):require_config_cache_release(tmp_path)
def test_json(tmp_path):assert json.loads(config_cache_release_json(tmp_path))["ready"] is False
def test_verify(tmp_path):assert config_cache_source_verify(tmp_path,config_cache_source_digest(tmp_path))
def test_exit(tmp_path):assert config_cache_release_exit_code(tmp_path)==1
