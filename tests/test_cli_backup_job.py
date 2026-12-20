import os
import sqlite3
from contextlib import closing
import pytest
from sqlalchemy.engine import make_url
from pyweb.cli_backup_job import backup_job, retention_preview
from pyweb.cli_backup_inventory import checksum

def test_sqlite_job(tmp_path):
    source=tmp_path/"source.db"
    with closing(sqlite3.connect(source)) as db:
        db.execute("CREATE TABLE example (id INTEGER)")
        db.commit()
    directory=tmp_path/"backups"
    directory.mkdir(mode=0o700)
    url=make_url("sqlite:///"+str(source))
    first=backup_job(url,directory)
    second=backup_job(url,directory)
    assert first["file"]!=second["file"]
    assert first["integrity_verified"]
    assert first["sha256"]==checksum(directory/first["file"])
    assert first["deleted"]==0
    assert not list(directory.glob(".pyweb-job-*"))

def test_retention_never_deletes(tmp_path):
    old=tmp_path/"pyweb-sqlite-20200101T000000Z-1234567890abcdef.db"
    old.write_bytes(b"old")
    os.utime(old,(1,1))
    unrelated=tmp_path/"other.db"
    unrelated.write_bytes(b"other")
    os.utime(unrelated,(1,1))
    rows=retention_preview(tmp_path,days=30)
    assert [row["File"] for row in rows]==[old.name]
    assert old.exists() and unrelated.exists()

def test_insecure_directory(tmp_path):
    directory=tmp_path/"backups"
    directory.mkdir(mode=0o755)
    with pytest.raises(ValueError,match="owner-only"):
        backup_job(make_url("sqlite:///missing.db"),directory)

def test_invalid_retention(tmp_path):
    with pytest.raises(ValueError,match="Retention"):
        backup_job(make_url("sqlite:///missing.db"),tmp_path,keep_days=0)
