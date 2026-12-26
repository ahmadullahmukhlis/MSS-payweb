from importlib.resources import files
from io import StringIO
import pytest
from sqlalchemy import create_engine,inspect,text
from sqlalchemy.exc import IntegrityError
from alembic.migration import MigrationContext
from alembic.operations import Operations
from pyweb.pennant_variant_assignments import VariantAssignment

ROOT=files("pyweb").joinpath("templates","application","database","migrations")
NAME="0018_variant_assignments.py.tmpl"

def load():
    scope={}
    exec(compile(ROOT.joinpath(NAME).read_text(),NAME,"exec"),scope)
    return scope

@pytest.fixture
def connection():
    engine=create_engine("sqlite://")
    with engine.begin() as c:
        load()["upgrade"](Operations(MigrationContext.configure(c)))
        yield c
    engine.dispose()

def test_order():
    names=sorted(p.name for p in ROOT.iterdir() if p.name[0].isdigit())
    assert names.index(NAME)>names.index("0017_redis_job_outbox.py.tmpl")

@pytest.mark.parametrize("dialect",["sqlite","postgresql","mysql"])
def test_offline_ddl(dialect):
    output=StringIO()
    op=Operations(MigrationContext.configure(dialect_name=dialect,
        opts={"as_sql":True,"output_buffer":output}))
    load()["upgrade"](op)
    sql=output.getvalue()
    assert "CREATE TABLE pyweb_variant_assignments" in sql
    assert "PRIMARY KEY (namespace, feature, subject)" in sql
    load()["downgrade"](op)
    assert "DROP TABLE pyweb_variant_assignments" in output.getvalue()

def test_model_columns(connection):
    table=VariantAssignment.__table__
    columns=inspect(connection).get_columns(table.name)
    assert {c["name"]:c["nullable"] for c in columns}=={c.name:c.nullable for c in table.columns}

def test_composite_key(connection):
    assert inspect(connection).get_pk_constraint("pyweb_variant_assignments")["constrained_columns"]==["namespace","feature","subject"]

def test_nullable_expiry(connection):
    connection.execute(text("INSERT INTO pyweb_variant_assignments VALUES ('n','f','s','control',NULL)"))
    assert connection.scalar(text("SELECT expires FROM pyweb_variant_assignments")) is None

def test_namespace_isolation(connection):
    connection.execute(text("INSERT INTO pyweb_variant_assignments VALUES ('n','f','s','control',NULL),('m','f','s','new',100)"))
    assert connection.scalar(text("SELECT COUNT(*) FROM pyweb_variant_assignments"))==2

def test_duplicate_identity(connection):
    connection.execute(text("INSERT INTO pyweb_variant_assignments VALUES ('n','f','s','control',NULL)"))
    with pytest.raises(IntegrityError):
        with connection.begin_nested():
            connection.execute(text("INSERT INTO pyweb_variant_assignments VALUES ('n','f','s','new',100)"))

def test_downgrade(connection):
    load()["downgrade"](Operations(MigrationContext.configure(connection)))
    assert not inspect(connection).has_table("pyweb_variant_assignments")
