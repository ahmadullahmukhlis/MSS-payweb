import pytest
import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations
from pyweb.schema import Schema,Blueprint

@pytest.fixture
def schema():
    e=sa.create_engine("sqlite://")
    with e.begin() as c:yield Schema(Operations(MigrationContext.configure(c))),c
    e.dispose()

def test_unknown_index_rejected_before_create(schema):
    s,c=schema
    def build(b):b.id();b.index("ix_missing",["missing"])
    with pytest.raises(ValueError):s.create("items",build)
    assert not s.has_table("items")

def test_duplicate_constraint_name_before_create(schema):
    s,c=schema
    def build(b):b.id();b.unique("duplicate",["id"]);b.index("duplicate",["id"])
    with pytest.raises(ValueError):s.create("items",build)
    assert not s.has_table("items")

def test_foreign_width_and_update_action(schema):
    s,c=schema
    s.create("parents",lambda b:b.id())
    def build(b):b.id();b.foreign_id("parent_id","parents",constraint_name="fk_parent",big=False,on_update="CASCADE")
    s.create("items",build)
    assert isinstance(sa.inspect(c).get_columns("items")[1]["type"],sa.Integer)
    assert sa.inspect(c).get_foreign_keys("items")[0]["options"]["onupdate"]=="CASCADE"

def test_unique_alter_roundtrip(schema):
    s,c=schema
    s.create("items",lambda b:(b.id(),b.string("name")))
    s.add_unique("items","uq_name",["name"])
    assert ("name",) in s.unique_column_groups("items")
    s.drop_constraint("items","uq_name",kind="unique")
    assert ("name",) not in s.unique_column_groups("items")

def test_flags_and_sync_callback(schema):
    s,c=schema
    b=Blueprint("items")
    with pytest.raises(ValueError):b.decimal("amount",True,0)
    with pytest.raises(ValueError):b.id().nullable("false")
    async def build(b):b.id()
    with pytest.raises(TypeError):s.create("items",build)
    assert not s.has_table("items")
