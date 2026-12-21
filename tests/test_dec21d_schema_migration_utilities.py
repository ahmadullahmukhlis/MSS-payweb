from pyweb.schema import Schema

def test_table_exists_all():
    import sqlalchemy as sa
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    e=sa.create_engine('sqlite://')
    with e.begin() as conn:
        conn.exec_driver_sql('CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT NOT NULL DEFAULT \'x\', qty INTEGER)')
        conn.exec_driver_sql('CREATE INDEX idx_qty ON items(qty)')
        s=Schema(Operations(MigrationContext.configure(conn)))
        assert s.table_exists_all(['items'])

def test_missing_tables():
    import sqlalchemy as sa
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    e=sa.create_engine('sqlite://')
    with e.begin() as conn:
        conn.exec_driver_sql('CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT NOT NULL DEFAULT \'x\', qty INTEGER)')
        conn.exec_driver_sql('CREATE INDEX idx_qty ON items(qty)')
        s=Schema(Operations(MigrationContext.configure(conn)))
        assert s.missing_tables(['items','other'])==('other',)

def test_required_columns():
    import sqlalchemy as sa
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    e=sa.create_engine('sqlite://')
    with e.begin() as conn:
        conn.exec_driver_sql('CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT NOT NULL DEFAULT \'x\', qty INTEGER)')
        conn.exec_driver_sql('CREATE INDEX idx_qty ON items(qty)')
        s=Schema(Operations(MigrationContext.configure(conn)))
        assert 'name' in s.required_columns('items')

def test_column_defaults():
    import sqlalchemy as sa
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    e=sa.create_engine('sqlite://')
    with e.begin() as conn:
        conn.exec_driver_sql('CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT NOT NULL DEFAULT \'x\', qty INTEGER)')
        conn.exec_driver_sql('CREATE INDEX idx_qty ON items(qty)')
        s=Schema(Operations(MigrationContext.configure(conn)))
        assert 'name' in s.column_defaults('items')

def test_foreign_keys():
    import sqlalchemy as sa
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    e=sa.create_engine('sqlite://')
    with e.begin() as conn:
        conn.exec_driver_sql('CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT NOT NULL DEFAULT \'x\', qty INTEGER)')
        conn.exec_driver_sql('CREATE INDEX idx_qty ON items(qty)')
        s=Schema(Operations(MigrationContext.configure(conn)))
        assert s.foreign_keys('items')==()

def test_index_columns():
    import sqlalchemy as sa
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    e=sa.create_engine('sqlite://')
    with e.begin() as conn:
        conn.exec_driver_sql('CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT NOT NULL DEFAULT \'x\', qty INTEGER)')
        conn.exec_driver_sql('CREATE INDEX idx_qty ON items(qty)')
        s=Schema(Operations(MigrationContext.configure(conn)))
        assert s.index_columns('items','idx_qty')==('qty',)

def test_drop_index_if_exists():
    import sqlalchemy as sa
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    e=sa.create_engine('sqlite://')
    with e.begin() as conn:
        conn.exec_driver_sql('CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT NOT NULL DEFAULT \'x\', qty INTEGER)')
        conn.exec_driver_sql('CREATE INDEX idx_qty ON items(qty)')
        s=Schema(Operations(MigrationContext.configure(conn)))
        assert s.drop_index_if_exists('items','idx_qty') and not s.has_index('items','idx_qty')

def test_drop_column_if_exists():
    import sqlalchemy as sa
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    e=sa.create_engine('sqlite://')
    with e.begin() as conn:
        conn.exec_driver_sql('CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT NOT NULL DEFAULT \'x\', qty INTEGER)')
        conn.exec_driver_sql('CREATE INDEX idx_qty ON items(qty)')
        s=Schema(Operations(MigrationContext.configure(conn)))
        assert not s.drop_column_if_exists('items','unknown')

def test_create_if_missing():
    import sqlalchemy as sa
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    e=sa.create_engine('sqlite://')
    with e.begin() as conn:
        conn.exec_driver_sql('CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT NOT NULL DEFAULT \'x\', qty INTEGER)')
        conn.exec_driver_sql('CREATE INDEX idx_qty ON items(qty)')
        s=Schema(Operations(MigrationContext.configure(conn)))
        assert s.create_if_missing('new_table',lambda b:b.id()) and s.has_table('new_table')

def test_add_if_missing():
    import sqlalchemy as sa
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    e=sa.create_engine('sqlite://')
    with e.begin() as conn:
        conn.exec_driver_sql('CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT NOT NULL DEFAULT \'x\', qty INTEGER)')
        conn.exec_driver_sql('CREATE INDEX idx_qty ON items(qty)')
        s=Schema(Operations(MigrationContext.configure(conn)))
        assert s.add_if_missing('items','note',lambda b:b.text('note').nullable()) and s.has_column('items','note')
