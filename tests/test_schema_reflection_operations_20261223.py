import pytest
import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations
from pyweb.schema import Schema


def test_schema_reflection_operations():
    engine = sa.create_engine("sqlite://")
    metadata = sa.MetaData()
    sa.Table("parents", metadata, sa.Column("id", sa.Integer, primary_key=True))
    children = sa.Table(
        "children", metadata,
        sa.Column("id", sa.Integer, nullable=False),
        sa.Column("parent_id", sa.Integer),
        sa.Column("amount", sa.Integer, nullable=False, server_default="0"),
        sa.PrimaryKeyConstraint("id", name="pk_children"),
        sa.ForeignKeyConstraint(["parent_id"], ["parents.id"], name="fk_parent"),
        sa.CheckConstraint("amount >= 0", name="ck_amount"),
    )
    sa.Index("ix_amount", children.c.amount)
    sa.Index("ux_parent", children.c.parent_id, unique=True)
    try:
        with engine.begin() as connection:
            metadata.create_all(connection)
            connection.execute(sa.text("CREATE VIEW child_view AS SELECT id FROM children"))
            schema = Schema(Operations(MigrationContext.configure(connection)))
            assert schema.has_view("child_view")
            assert not schema.has_view("children")
            assert schema.missing_columns("children", ["id", "missing"]) == ("missing",)
            definition = schema.column_definition("children", "amount")
            assert definition["type"] == "INTEGER"
            assert definition["nullable"] is False
            assert definition["default"] is not None
            assert schema.unique_indexes("children") == ("ux_parent",)
            assert schema.nonunique_indexes("children") == ("ix_amount",)
            assert schema.check_constraints("children") == ({"name": "ck_amount", "sqltext": "amount >= 0"},)
            assert schema.foreign_key_names("children") == ("fk_parent",)
            assert schema.has_foreign_key("children", "fk_parent")
            assert not schema.has_foreign_key("children", "absent")
            assert schema.primary_key_name("children") == "pk_children"
            assert schema.foreign_key_target("children", "fk_parent") == ("parents", ("id",))
            with pytest.raises(KeyError):
                schema.column_definition("children", "absent")
            with pytest.raises(KeyError):
                schema.foreign_key_target("children", "absent")
    finally:
        engine.dispose()
