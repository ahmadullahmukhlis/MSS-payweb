import os
import py_compile
import pytest
from sqlalchemy import inspect
from pyweb.database import Database
from pyweb.migrations import Migrator


SOURCE = """from sqlalchemy import Column,Integer
def upgrade(op):
    op.create_table("beta_old_table",Column("id",Integer,primary_key=True))
def downgrade(op):
    op.drop_table("beta_old_table")
"""


@pytest.fixture
def migrator(tmp_path):
    db=Database("sqlite://")
    root=tmp_path/"migrations"
    root.mkdir()
    try:yield Migrator(db,root)
    finally:db.dispose()


def test_migration_uses_current_source_not_stale_bytecode(migrator):
    path=migrator.root/"001_example.py"
    path.write_text(SOURCE)
    py_compile.compile(str(path),doraise=True)
    before=path.stat()
    path.write_text(SOURCE.replace("beta_old_table","beta_new_table"))
    os.utime(path,ns=(before.st_atime_ns,before.st_mtime_ns))
    assert migrator.upgrade()==[path.name]
    assert inspect(migrator.db.engine).has_table("beta_new_table")
    assert not inspect(migrator.db.engine).has_table("beta_old_table")
    assert migrator.rollback_steps()==[path.name]


def test_outside_source_and_symlink_rejected(migrator):
    outside=migrator.root.parent/"001_external.py"
    outside.write_text(SOURCE)
    link=migrator.root/outside.name
    try:link.symlink_to(outside)
    except (OSError,NotImplementedError):pytest.skip("Symlinks unavailable")
    with pytest.raises(KeyError):migrator.migration_source(link.name)
    with pytest.raises(KeyError):migrator.upgrade()
    assert not migrator.history()
    assert not inspect(migrator.db.engine).has_table("beta_old_table")


def test_direct_load_cannot_bypass_inventory(migrator):
    path=migrator.root/"001_example.py"
    path.write_text(SOURCE)
    outside=migrator.root.parent/path.name
    outside.write_text(SOURCE)
    with pytest.raises(ValueError):migrator.load(outside)


@pytest.mark.parametrize("source",[
    "async def upgrade(op): pass\ndef downgrade(op): pass",
    "def upgrade(op): pass\nasync def downgrade(op): pass",
    "def upgrade(op,missing): pass\ndef downgrade(op): pass",
    "async def work(): pass\ndef upgrade(op): return work()\ndef downgrade(op): pass",
])
def test_invalid_entrypoints_never_advance_ledger(migrator,source):
    (migrator.root/"001_bad.py").write_text(source)
    with pytest.raises((ValueError,TypeError)):migrator.upgrade()
    assert not migrator.history()


def test_source_budget_and_nonregular_files(migrator):
    path=migrator.root/"001_large.py"
    path.write_bytes(b"#"+b"x"*1048576)
    with pytest.raises(ValueError):migrator.load(path)
    directory=migrator.root/"002_directory.py"
    directory.mkdir()
    with pytest.raises(KeyError):migrator.migration_source(directory.name)
