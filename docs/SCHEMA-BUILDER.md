# Schema builder
Use the existing migration generator, then wrap its Alembic Operations argument:

    from pyweb.schema import Schema

    def upgrade(op):
        def products(t):
            t.id()
            t.string("name", 120).unique()
            t.decimal("price", 12, 2)
            t.timestamps()
            t.soft_deletes()
        Schema(op).create("products", products)

    def downgrade(op):
        Schema(op).drop("products")

The builder includes integer, big integer, string, text, boolean, numeric, JSON, UUID, date and timestamp columns; nullable and literal server defaults; primary, unique, foreign and index constraints; table inspection, rename, drop, add/drop/rename columns, and explicit index management. Use Schema.batch for dialect-dependent type changes and constraint modifications.

These are trusted migration operations, not user-facing SQL. Defaults are strings interpreted by the database. SQLite batch changes may require extra handling of foreign keys and unnamed constraints. DDL transactional behavior varies by engine. Back up before destructive changes. Tests are authored for SQLite; PostgreSQL and MySQL integration remain unverified.

Run python -m pytest -q tests/test_schema_builder.py.
