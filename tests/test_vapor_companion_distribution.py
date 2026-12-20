import importlib,json
from pathlib import Path
import pytest
@pytest.fixture
def pkg(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/"packages/vapor/src"))
    return importlib.import_module("mss_pyweb_vapor")
def test_manifest(pkg,tmp_path):
    p=pkg.write_manifest(pkg.LambdaConfig("Shop"),tmp_path/"template.json")
    assert json.loads(p.read_text())["Resources"]["Shop"]["Type"]=="AWS::Serverless::Function"
def test_handler(pkg,tmp_path):
    p=pkg.write_manifest(pkg.LambdaConfig("Shop"),tmp_path/"template.json")
    assert json.loads(p.read_text())["Resources"]["Shop"]["Properties"]["Handler"]=="lambda_entry.handler"
def test_memory(pkg,tmp_path):
    p=pkg.write_manifest(pkg.LambdaConfig("Shop",memory=1024),tmp_path/"t.json")
    assert json.loads(p.read_text())["Resources"]["Shop"]["Properties"]["MemorySize"]==1024
def test_schedule(pkg,tmp_path):
    p=pkg.write_manifest(pkg.LambdaConfig("Shop"),tmp_path/"t.json",schedule_minutes=1)
    props=json.loads(p.read_text())["Resources"]["Shop"]["Properties"]
    assert props["Events"]["Tick"]["Properties"]["Schedule"]=="rate(1 minute)"
def test_disabled(pkg,tmp_path):
    p=pkg.write_manifest(pkg.LambdaConfig("Shop"),tmp_path/"t.json",schedule_minutes=5)
    assert json.loads(p.read_text())["Resources"]["Shop"]["Properties"]["Events"]["Tick"]["Properties"]["Enabled"] is False
def test_no_overwrite(pkg,tmp_path):
    p=tmp_path/"t.json";p.write_text("keep")
    with pytest.raises(FileExistsError):pkg.write_manifest(pkg.LambdaConfig("Shop"),p)
    assert p.read_text()=="keep"
def test_suffix(pkg,tmp_path):
    with pytest.raises(ValueError):pkg.write_manifest(pkg.LambdaConfig("Shop"),tmp_path/"t.yaml")
def test_invalid_schedule(pkg,tmp_path):
    p=tmp_path/"t.json"
    with pytest.raises(ValueError):pkg.write_manifest(pkg.LambdaConfig("Shop"),p,schedule_minutes=0)
    assert not p.exists()
def test_invalid_config(pkg,tmp_path):
    with pytest.raises(TypeError):pkg.write_manifest({},tmp_path/"t.json")
def test_scheduled_handler(pkg):
    assert pkg.schedule_handler(lambda:True)({"task":"scheduled"},None)=={"completed":True}
