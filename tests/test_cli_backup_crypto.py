import pytest
from pyweb import cli_backup_crypto as crypto

def test_round_trip(tmp_path):
    key=tmp_path/"key"
    source=tmp_path/"backup.sql"
    encrypted=tmp_path/"backup.enc"
    restored=tmp_path/"restored.sql"
    source.write_bytes(b"private database content")
    crypto.create_key(key)
    assert key.stat().st_mode & 0o077==0
    crypto.transform(source,encrypted,key)
    assert b"private database content" not in encrypted.read_bytes()
    crypto.transform(encrypted,restored,key,decrypt=True)
    assert restored.read_bytes()==source.read_bytes()
    assert restored.stat().st_mode & 0o077==0

def test_wrong_key_and_tampering(tmp_path):
    key=tmp_path/"key"
    wrong=tmp_path/"wrong"
    source=tmp_path/"backup.sql"
    encrypted=tmp_path/"backup.enc"
    restored=tmp_path/"restored.sql"
    crypto.create_key(key)
    crypto.create_key(wrong)
    source.write_bytes(b"data")
    crypto.transform(source,encrypted,key)
    with pytest.raises(ValueError,match="authentication"):
        crypto.transform(encrypted,restored,wrong,decrypt=True)
    assert not restored.exists()
    encrypted.write_bytes(b"invalid")
    with pytest.raises(ValueError,match="authentication"):
        crypto.transform(encrypted,restored,key,decrypt=True)
    assert not restored.exists()

def test_permissions_and_overwrite(tmp_path):
    key=tmp_path/"key"
    crypto.create_key(key)
    with pytest.raises(FileExistsError):crypto.create_key(key)
    key.chmod(0o644)
    with pytest.raises(ValueError,match="owner-only"):crypto.load_key(key)

def test_limit(tmp_path,monkeypatch):
    key=tmp_path/"key"
    source=tmp_path/"source"
    destination=tmp_path/"destination"
    crypto.create_key(key)
    source.write_bytes(b"12345")
    monkeypatch.setattr(crypto,"MAX_PLAINTEXT",4)
    with pytest.raises(ValueError,match="size"):crypto.transform(source,destination,key)
    assert not destination.exists()

def test_cli(tmp_path,monkeypatch,capsys):
    from pyweb.cli import main
    monkeypatch.chdir(tmp_path)
    assert main(["db:backup-key","key","--json"])==0
    assert (tmp_path/"key").read_text().strip() not in capsys.readouterr().out
