import hashlib
import json
import os
from io import StringIO
import pytest
from pyweb.cli_backup_inventory import inventory, show_checksum, show_inventory

def test_inventory(tmp_path):
    path=tmp_path/"backup.dump"
    path.write_bytes(b"private contents")
    path.chmod(0o600)
    (tmp_path/"notes.txt").write_text("ignore")
    (tmp_path/"linked.sql").symlink_to(path)
    rows=inventory(tmp_path)
    assert len(rows)==1
    assert rows[0]["File"]=="backup.dump"
    assert rows[0]["Owner only"]
    assert "private contents" not in json.dumps(rows)

def test_retention_preview(tmp_path):
    old=tmp_path/"old.db"
    old.write_bytes(b"old")
    os.utime(old,(100,100))
    recent=tmp_path/"recent.sql"
    recent.write_bytes(b"recent")
    os.utime(recent,(200000,200000))
    rows=inventory(tmp_path,older_than=1,now=200000)
    assert [r["File"] for r in rows]==["old.db"]
    assert old.exists() and recent.exists()

def test_checksum(tmp_path):
    path=tmp_path/"backup.sql"
    path.write_bytes(b"example")
    digest=hashlib.sha256(b"example").hexdigest()
    out=StringIO()
    assert show_checksum(path,expected=digest.upper(),as_json=True,stream=out)==0
    assert json.loads(out.getvalue())["matches"] is True
    assert show_checksum(path,expected="0"*64,stream=StringIO())==1
    with pytest.raises(ValueError):show_checksum(path,expected="invalid")

def test_invalid_age(tmp_path):
    with pytest.raises(ValueError):inventory(tmp_path,older_than=0)

def test_cli(tmp_path,monkeypatch,capsys):
    from pyweb.cli import main
    monkeypatch.chdir(tmp_path)
    (tmp_path/"app.db").write_bytes(b"example")
    assert main(["db:backup-list",".","--json"])==0
    assert json.loads(capsys.readouterr().out)[0]["File"]=="app.db"
