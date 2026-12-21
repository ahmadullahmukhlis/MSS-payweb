from pyweb.schema import Schema
import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations

def test_tables():
    engine=sa.create_engine('sqlite://')
    with engine.begin() as connection:
        connection.exec_driver_sql('CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, quantity INTEGER)')
        connection.exec_driver_sql('CREATE INDEX idx_quantity ON items(quantity)')
        schema=Schema(Operations(MigrationContext.configure(connection)))
        assert schema.tables()==('items',)

def test_views():
    engine=sa.create_engine('sqlite://')
    with engine.begin() as connection:
        connection.exec_driver_sql('CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, quantity INTEGER)')
        connection.exec_driver_sql('CREATE INDEX idx_quantity ON items(quantity)')
        schema=Schema(Operations(MigrationContext.configure(connection)))
        assert schema.views()==()

def test_columns():
    engine=sa.create_engine('sqlite://')
    with engine.begin() as connection:
        connection.exec_driver_sql('CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, quantity INTEGER)')
        connection.exec_driver_sql('CREATE INDEX idx_quantity ON items(quantity)')
        schema=Schema(Operations(MigrationContext.configure(connection)))
        assert schema.columns('items')==('id','name','quantity')

def test_has_columns():
    engine=sa.create_engine('sqlite://')
    with engine.begin() as connection:
        connection.exec_driver_sql('CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, quantity INTEGER)')
        connection.exec_driver_sql('CREATE INDEX idx_quantity ON items(quantity)')
        schema=Schema(Operations(MigrationContext.configure(connection)))
        assert schema.has_columns('items',['id','name'])

def test_column_type():
    engine=sa.create_engine('sqlite://')
    with engine.begin() as connection:
        connection.exec_driver_sql('CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, quantity INTEGER)')
        connection.exec_driver_sql('CREATE INDEX idx_quantity ON items(quantity)')
        schema=Schema(Operations(MigrationContext.configure(connection)))
        assert schema.column_type('items','quantity')=='INTEGER'

def test_nullable_columns():
    engine=sa.create_engine('sqlite://')
    with engine.begin() as connection:
        connection.exec_driver_sql('CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, quantity INTEGER)')
        connection.exec_driver_sql('CREATE INDEX idx_quantity ON items(quantity)')
        schema=Schema(Operations(MigrationContext.configure(connection)))
        assert 'quantity' in schema.nullable_columns('items') and 'name' not in schema.nullable_columns('items')

def test_primary_columns():
    engine=sa.create_engine('sqlite://')
    with engine.begin() as connection:
        connection.exec_driver_sql('CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, quantity INTEGER)')
        connection.exec_driver_sql('CREATE INDEX idx_quantity ON items(quantity)')
        schema=Schema(Operations(MigrationContext.configure(connection)))
        assert schema.primary_columns('items')==('id',)

def test_index_names():
    engine=sa.create_engine('sqlite://')
    with engine.begin() as connection:
        connection.exec_driver_sql('CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, quantity INTEGER)')
        connection.exec_driver_sql('CREATE INDEX idx_quantity ON items(quantity)')
        schema=Schema(Operations(MigrationContext.configure(connection)))
        assert schema.index_names('items')==('idx_quantity',)

def test_has_index():
    engine=sa.create_engine('sqlite://')
    with engine.begin() as connection:
        connection.exec_driver_sql('CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, quantity INTEGER)')
        connection.exec_driver_sql('CREATE INDEX idx_quantity ON items(quantity)')
        schema=Schema(Operations(MigrationContext.configure(connection)))
        assert schema.has_index('items','idx_quantity')

def test_unique_column_groups():
    engine=sa.create_engine('sqlite://')
    with engine.begin() as connection:
        connection.exec_driver_sql('CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, quantity INTEGER)')
        connection.exec_driver_sql('CREATE INDEX idx_quantity ON items(quantity)')
        schema=Schema(Operations(MigrationContext.configure(connection)))
        assert schema.unique_column_groups('items')==(('name',),)
