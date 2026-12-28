import pytest
import sqlalchemy as sa
from pyweb.database import Database
from pyweb.migrations import Migrator
from pyweb.migration_generator import MigrationGenerator,_write_exclusive

@pytest.fixture
def setup(tmp_path):
    db=Database("sqlite://");meta=sa.MetaData()
    table=sa.Table("items",meta,sa.Column("id",sa.Integer,primary_key=True))
    m=Migrator(db,tmp_path/"migrations")
    g=MigrationGenerator(m,meta);g.generate("create");m.upgrade()
    with db.transaction() as s:s.execute(table.insert().values(id=1))
    yield db,meta,table,m,g
    db.dispose()

def test_required_column_without_server_default_requires_review(setup):
    _,_,table,m,g=setup
    table.append_column(sa.Column("required",sa.Integer,nullable=False,default=1))
    assert g.review_report()["requires_review"] and g.destructive_changes()[0]["column"]=="required"
    with pytest.raises(ValueError,match="destructive"):g.generate("required")
    assert not m.pending()

def test_required_column_with_server_default_can_apply(setup):
    db,_,table,m,g=setup
    table.append_column(sa.Column("required",sa.Integer,nullable=False,server_default=sa.text("1")))
    assert not g.review_report()["requires_review"]
    g.generate("required");m.upgrade()
    with db.transaction() as s:assert s.scalar(sa.select(table.c.required))==1

def test_missing_applied_source_blocks_generation(setup):
    _,_,table,m,g=setup
    (m.root/m.history()[0]).unlink()
    table.append_column(sa.Column("name",sa.String(20)))
    with pytest.raises(ValueError,match="missing"):g.generate("name")

def test_nonboolean_destructive_approval(setup):
    *_,g=setup
    with pytest.raises(ValueError):g.generate("bad",allow_destructive="yes")

def test_atomic_exclusive_output(tmp_path):
    p=tmp_path/"migration.py"
    _write_exclusive(p,"first")
    with pytest.raises(FileExistsError):_write_exclusive(p,"second")
    assert p.read_text()=="first" and list(tmp_path.iterdir())==[p]
