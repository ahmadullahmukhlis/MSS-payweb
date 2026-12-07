import pytest
from pyweb import Database
from pyweb.migrations import Migrator
from sqlalchemy import inspect
def test_lifecycle(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"db.sqlite"))
    folder=tmp_path/"migrations";folder.mkdir()
    for i in range(2):
        (folder/f"000{i}_create.py").write_text(f"import sqlalchemy as sa\ndef upgrade(op):op.create_table('table_{i}',sa.Column('id',sa.Integer,primary_key=True))\ndef downgrade(op):op.drop_table('table_{i}')\n")
    m=Migrator(db,folder)
    assert len(m.plan())==2
    assert m.upgrade(1)==["0000_create.py"]
    assert m.history()==["0000_create.py"]
    assert len(m.upgrade())==1
    assert m.plan(rollback=True)==["0001_create.py","0000_create.py"]
    assert len(m.rollback_steps(2))==2
    assert not inspect(db.engine).has_table("table_0")
    assert m.history()==[]
    db.engine.dispose()
def test_failed_sqlite_migration_rolls_back(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"db.sqlite"))
    (tmp_path/"0001_bad.py").write_text("import sqlalchemy as sa\ndef upgrade(op):\n    op.create_table('broken',sa.Column('id',sa.Integer))\n    raise RuntimeError('stop')\ndef downgrade(op):pass\n")
    m=Migrator(db,tmp_path)
    with pytest.raises(RuntimeError):m.upgrade()
    assert not inspect(db.engine).has_table("broken")
    assert m.history()==[]
    db.engine.dispose()
