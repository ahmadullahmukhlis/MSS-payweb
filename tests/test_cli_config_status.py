import json
import os
from io import StringIO
from pyweb.config_cache import Config
from pyweb.cli_config_status import cache_status, show_cache_status

def test_uncached(tmp_path):
    assert cache_status(tmp_path)=={"status":"uncached","source_files":0}

def test_cached_metadata(tmp_path):
    (tmp_path/"config").mkdir()
    source=tmp_path/"config/app.json"
    source.write_text('{"secret":"never-display-this"}')
    path=Config.build(tmp_path)
    result=cache_status(tmp_path)
    assert result["status"]=="cached"
    assert result["owner_only"]
    assert not result["newer_source_files"]
    out=StringIO()
    assert show_cache_status(tmp_path,as_json=True,stream=out)==0
    assert "never-display-this" not in out.getvalue()
    assert json.loads(out.getvalue())["source_files"]==1
    os.utime(source,ns=(path.stat().st_mtime_ns+1000000000,)*2)
    assert cache_status(tmp_path)["newer_source_files"]

def test_invalid_symlink(tmp_path):
    path=Config.cache_path(tmp_path)
    path.parent.mkdir(parents=True)
    path.symlink_to(tmp_path/"missing")
    assert cache_status(tmp_path)["status"]=="invalid"

def test_insecure_permissions(tmp_path):
    path=Config.build(tmp_path)
    path.chmod(0o644)
    assert show_cache_status(tmp_path,stream=StringIO())==1
