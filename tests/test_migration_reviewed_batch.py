import pytest
from sqlalchemy import inspect
from pyweb.database import Database
from pyweb.migrations import Migrator

GOOD="""from sqlalchemy import Column,Integer
def upgrade(op):
    op.create_table("reviewed_table",Column("id",Integer,primary_key=True))
def downgrade(op):
    op.drop_table("reviewed_table")
"""

@pytest.fixture
def m(tmp_path):
    db=Database("sqlite://")
    (tmp_path/"001_create.py").write_text(GOOD)
    yield Migrator(db,tmp_path)
    db.engine.dispose()

def test_review_does_not_apply(m):
    r=m.review_batch()
    assert r["selected"]==["001_create.py"]
    assert "reviewed_table" not in inspect(m.db.engine).get_table_names()
    assert m.history()==[]

def test_apply_review(m):
    assert m.apply_reviewed_batch(m.review_batch(),confirmed=True)==("001_create.py",)
    assert "reviewed_table" in inspect(m.db.engine).get_table_names()

def test_confirmation(m):
    with pytest.raises(PermissionError):m.apply_reviewed_batch(m.review_batch(),confirmed=1)

def test_source_drift(m):
    r=m.review_batch()
    (m.root/"001_create.py").write_text(GOOD+"\n# changed")
    with pytest.raises(ValueError,match="review changed"):m.apply_reviewed_batch(r,confirmed=True)
    assert not m.history()

def test_ledger_drift(m):
    r=m.review_batch()
    m.upgrade()
    with pytest.raises(ValueError,match="review changed"):m.apply_reviewed_batch(r,confirmed=True)

def test_file_inventory_drift(m):
    r=m.review_batch()
    (m.root/"002_more.py").write_text(GOOD)
    with pytest.raises(ValueError,match="review changed"):m.apply_reviewed_batch(r,confirmed=True)

def test_rollback_review(m):
    m.upgrade()
    assert m.apply_reviewed_batch(m.review_batch(rollback=True),confirmed=True)==("001_create.py",)
    assert "reviewed_table" not in inspect(m.db.engine).get_table_names()

def test_batch_rollback_on_failure(m):
    (m.root/"002_fail.py").write_text("def upgrade(op): raise RuntimeError('failed')\ndef downgrade(op): pass")
    r=m.review_batch()
    with pytest.raises(RuntimeError,match="failed"):m.apply_reviewed_batch(r,confirmed=True)
    assert "reviewed_table" not in inspect(m.db.engine).get_table_names()
    assert not m.history()

def test_review_tampering(m):
    r=m.review_batch()
    r["sources"]={}
    with pytest.raises(ValueError):m.apply_reviewed_batch(r,confirmed=True)

def test_bounded_source_and_entrypoints(m):
    with pytest.raises(ValueError):m.review_batch(max_source_bytes=10)
    (m.root/"002_bad.py").write_text("async def upgrade(op): pass\ndef downgrade(op): pass")
    with pytest.raises(ValueError):m.review_batch()
