import pytest
from sqlalchemy import inspect
from pyweb.database import Database
from pyweb.migrations import Migrator

GOOD="""from sqlalchemy import Column,Integer
def upgrade(op):op.create_table("review_admission_row",Column("id",Integer,primary_key=True))
def downgrade(op):op.drop_table("review_admission_row")
"""

@pytest.fixture
def migrator(tmp_path):
    db=Database("sqlite://")
    (tmp_path/"001_good.py").write_text(GOOD)
    yield Migrator(db,tmp_path)
    db.dispose()

def test_reject_duplicate_async_entrypoint(migrator):
    (migrator.root/"002_bad.py").write_text("def upgrade(op):pass\nasync def upgrade(op):pass\ndef downgrade(op):pass")
    with pytest.raises(ValueError):migrator.review_batch()

def test_reject_required_extra_arguments(migrator):
    (migrator.root/"002_bad.py").write_text("def upgrade(op,required):pass\ndef downgrade(op):pass")
    with pytest.raises(ValueError):migrator.review_batch()

def test_runtime_rebinding_preflight(migrator):
    (migrator.root/"002_bad.py").write_text("def upgrade(op):pass\ndef downgrade(op):pass\nupgrade=lambda a,b:None")
    review=migrator.review_batch()
    with pytest.raises(ValueError):migrator.apply_reviewed_batch(review,confirmed=True)
    assert "review_admission_row" not in inspect(migrator.db.engine).get_table_names()

def test_review_shape_and_digest(migrator):
    review=migrator.review_batch()
    for invalid in ({**review,"digest":"x"*64},{**review,"files":None},{**review,"steps":True}):
        with pytest.raises(ValueError):migrator.apply_reviewed_batch(invalid,confirmed=True)
    assert not migrator.history()

def test_valid_upgrade_and_downgrade(migrator):
    assert migrator.apply_reviewed_batch(migrator.review_batch(),confirmed=True)==("001_good.py",)
    assert migrator.apply_reviewed_batch(migrator.review_batch(rollback=True),confirmed=True)==("001_good.py",)
