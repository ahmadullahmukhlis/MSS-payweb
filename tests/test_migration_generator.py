import pytest
import sqlalchemy as sa
from pyweb import Database
from pyweb.migrations import Migrator
from pyweb.migration_generator import MigrationGenerator

@pytest.fixture
def setup(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"db.sqlite"))
    metadata=sa.MetaData()
    sa.Table("products",metadata,sa.Column("id",sa.Integer,primary_key=True))
    migrator=Migrator(db,tmp_path/"migrations")
    yield db,metadata,migrator,MigrationGenerator(migrator,metadata)
    db.engine.dispose()

def test_create_review_apply_rollback(setup):
    db,metadata,m,g=setup
    assert g.drift()
    assert g.changes()[0]["operation"]=="CreateTableOp"
    path=g.generate("products")
    assert path.is_file()
    assert g.pending()==[path.name]
    with pytest.raises(ValueError,match="pending"):g.generate("again")
    assert m.upgrade()==[path.name]
    assert not g.drift()
    assert g.generate("nothing") is None
    assert m.rollback()
    assert not sa.inspect(db.engine).has_table("products")

def test_add_column(setup):
    db,metadata,m,g=setup
    g.generate("create");m.upgrade()
    metadata.tables["products"].append_column(sa.Column("name",sa.String(80),nullable=True))
    g.generate("add_name");m.upgrade()
    assert "name" in [x["name"] for x in sa.inspect(db.engine).get_columns("products")]
    assert not g.drift()

def test_destructive_guard(setup):
    db,metadata,m,g=setup
    g.generate("create");m.upgrade()
    with db.engine.begin() as c:c.exec_driver_sql("ALTER TABLE products ADD COLUMN old VARCHAR(20)")
    with pytest.raises(ValueError,match="destructive"):g.generate("remove_old")
    assert g.generate("remove_old",allow_destructive=True).exists()

def test_unmanaged_table_preserved(setup):
    db,metadata,m,g=setup
    g.generate("create");m.upgrade()
    with db.engine.begin() as c:c.exec_driver_sql("CREATE TABLE unrelated (id INTEGER)")
    assert not g.drift()

def test_dump_and_validation(setup,tmp_path):
    db,metadata,m,g=setup
    assert "CREATE TABLE products" in g.schema_sql()
    p=g.dump(tmp_path/"schema.sql")
    assert p.read_text()==g.schema_sql()
    with pytest.raises(FileExistsError):g.dump(p)
    with pytest.raises(ValueError):g.generate("../bad")
    with pytest.raises(TypeError):MigrationGenerator(m,{})
