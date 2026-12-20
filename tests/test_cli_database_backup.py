import sqlite3
from contextlib import closing
from io import StringIO
import json
import pytest
from sqlalchemy.engine import make_url
from pyweb.cli_database_backup import copy_database, verify_database, configured_sqlite_file, run_backup_command

def make_database(path):
    with closing(sqlite3.connect(path)) as connection:
        connection.execute("CREATE TABLE products (id INTEGER PRIMARY KEY, name TEXT)")
        connection.execute("INSERT INTO products VALUES (1, 'private')")
        connection.commit()

def test_backup_restore(tmp_path):
    source=tmp_path/"app.db"
    backup=tmp_path/"backup.db"
    restored=tmp_path/"restored.db"
    make_database(source)
    assert copy_database(source,backup)["verified"]
    assert verify_database(backup)["verified"]
    with pytest.raises(ValueError,match="--yes"):
        run_backup_command("restore",source=backup,destination=restored)
    assert not restored.exists()
    out=StringIO()
    assert run_backup_command("restore",source=backup,destination=restored,confirmed=True,as_json=True,stream=out)==0
    assert json.loads(out.getvalue())["verified"]
    assert "private" not in out.getvalue()
    with closing(sqlite3.connect(restored)) as connection:
        assert connection.execute("SELECT name FROM products").fetchone()==("private",)

def test_no_overwrite(tmp_path):
    source=tmp_path/"app.db"
    make_database(source)
    before=source.read_bytes()
    with pytest.raises(FileExistsError):copy_database(source,source)
    assert source.read_bytes()==before

def test_corrupt(tmp_path):
    source=tmp_path/"bad.db"
    source.write_bytes(b"not sqlite")
    with pytest.raises(ValueError):verify_database(source)
    destination=tmp_path/"backup.db"
    with pytest.raises(ValueError):copy_database(source,destination)
    assert not destination.exists()

def test_unsupported_urls():
    for value in ("sqlite:///:memory:","postgresql://localhost/example"):
        with pytest.raises(ValueError):configured_sqlite_file(make_url(value))
