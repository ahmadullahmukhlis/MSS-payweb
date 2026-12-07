import sqlalchemy as sa
import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from pyweb import Database
from pyweb.schema import Schema, Blueprint

def test_schema_lifecycle():
    db=Database("sqlite://")
    with db.engine.begin() as c:
        schema=Schema(Operations(MigrationContext.configure(c)))
        schema.create("parents",lambda t:t.id())
        def build(t):
            t.id()
            t.integer("parent_id")
            t.string("name",80).default("unknown")
            t.decimal("price",10,2)
            t.json("payload").nullable()
            t.timestamps()
            t.soft_deletes()
            t.foreign("fk_parent",["parent_id"],"parents",["id"],"CASCADE")
            t.unique("uq_name",["name"])
            t.index("ix_parent",["parent_id"])
        schema.create("items",build)
        assert schema.has_table("items")
        assert schema.has_column("items","deleted_at")
        assert sa.inspect(c).get_foreign_keys("items")[0]["referred_table"]=="parents"
        assert any(x["name"]=="ix_parent" for x in sa.inspect(c).get_indexes("items"))
        schema.add("items",lambda t:t.boolean("enabled").default("1"))
        assert schema.has_column("items","enabled")
        schema.rename_column("items","enabled","active")
        assert schema.has_column("items","active")
        schema.drop_column("items","active")
        assert not schema.has_column("items","active")
        schema.rename("items","products")
        schema.drop("products")
        schema.drop_if_exists("parents")
        assert not schema.has_table("products")
    db.engine.dispose()

def test_invalid_identifiers_and_constraints():
    with pytest.raises(ValueError):Blueprint("bad;name")
    b=Blueprint("items")
    b.id()
    with pytest.raises(ValueError):b.id()
    with pytest.raises(ValueError):b.foreign("fk",["a","b"],"parent",["id"])
