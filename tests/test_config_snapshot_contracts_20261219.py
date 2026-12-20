import pytest
from pyweb import config_safe_snapshot as m
from types import SimpleNamespace
def settings():
    return SimpleNamespace(name="App",environment="prod",debug=False,cors_origins=["https://example.com"],database_url="secret")

def test_public_snapshot():
    assert "database_url" not in m.public_snapshot(settings())

def test_validate_snapshot():
    with pytest.raises(ValueError):m.validate_snapshot({"secret":"x"})

def test_snapshot_bytes():
    assert b"secret" not in m.snapshot_bytes(m.public_snapshot(settings()))

def test_snapshot_digest():
    assert len(m.snapshot_digest(m.public_snapshot(settings())))==64

def test_read_snapshot(tmp_path):
    p=tmp_path/"config.json";p.write_bytes(m.snapshot_bytes(m.public_snapshot(settings())));assert m.read_snapshot(p)["name"]=="App"

def test_snapshot_changes():
    a=m.public_snapshot(settings());assert m.snapshot_changes(a,{**a,"debug":True})==("debug",)

def test_write_snapshot(tmp_path):
    p=tmp_path/"a";m.write_snapshot(m.public_snapshot(settings()),p);assert m.read_snapshot(p)["debug"] is False

def test_snapshot_matches(tmp_path):
    p=tmp_path/"a";a=m.public_snapshot(settings());m.write_snapshot(a,p);assert m.snapshot_matches(p,a)

def test_require_snapshot(tmp_path):
    p=tmp_path/"a";a=m.public_snapshot(settings());m.write_snapshot(a,p)
    with pytest.raises(ValueError):m.require_snapshot(p,{**a,"debug":True})

def test_snapshot_report():
    assert m.snapshot_report(m.public_snapshot(settings()))["bytes"]>0
