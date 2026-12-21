from pyweb import schema_introspection as m
import pytest
from sqlalchemy import create_engine

@pytest.fixture
def db():
    engine=create_engine('sqlite://')
    with engine.begin() as c:
        c.exec_driver_sql('CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT NOT NULL UNIQUE, age INTEGER CHECK(age >= 0), active INTEGER DEFAULT 1)')
        c.exec_driver_sql('CREATE INDEX ix_users_age ON users(age)')
        c.exec_driver_sql('CREATE TABLE orders (id INTEGER PRIMARY KEY, user_id INTEGER REFERENCES users(id))')
    yield engine
    engine.dispose()


def test_check_constraints(db):
    assert len(m.check_constraints(db,'users')) == 1

def test_index_names(db):
    assert m.index_names(db,'users') == ('ix_users_age',)

def test_has_index(db):
    assert m.has_index(db,'users','ix_users_age') is True

def test_column_count(db):
    assert m.column_count(db,'users') == 4

def test_table_count(db):
    assert m.table_count(db) == 2

def test_nonnullable_columns(db):
    assert 'email' in m.nonnullable_columns(db,'users')

def test_foreign_key_columns(db):
    assert m.foreign_key_columns(db,'orders') == ('user_id',)

def test_has_primary_key(db):
    assert m.has_primary_key(db,'users') is True

def test_defaulted_columns(db):
    assert m.defaulted_columns(db,'users') == ('active',)

def test_column_type(db):
    assert m.column_type(db,'users','email') == 'TEXT'
