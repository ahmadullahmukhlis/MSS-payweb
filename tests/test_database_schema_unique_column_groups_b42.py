import pytest
from sqlalchemy import create_engine,text
from types import SimpleNamespace
from pyweb.database_schema_unique_column_groups import unique_groups,require_unique_groups
@pytest.fixture
def db():
    e=create_engine('sqlite://')
    with e.begin() as c:
        c.execute(text('CREATE TABLE items (id INTEGER PRIMARY KEY,a INTEGER,b INTEGER,c INTEGER,UNIQUE(a,b))'))
        c.execute(text('CREATE UNIQUE INDEX ux_c ON items(c) WHERE c > 0'))
        c.execute(text('CREATE INDEX ix_b ON items(b)'))
    yield SimpleNamespace(engine=e)
    e.dispose()

def test_primary_key(db):
    assert require_unique_groups(db,'items',[['id']])

def test_compound(db):
    assert require_unique_groups(db,'items',[['b','a']])

def test_partial_index_excluded(db):
    assert frozenset(['c']) not in unique_groups(db,'items')

def test_nonunique_index_excluded(db):
    assert frozenset(['b']) not in unique_groups(db,'items')

def test_missing(db):
    with pytest.raises(ValueError): require_unique_groups(db,'items',[['a']])

def test_unknown_table(db):
    with pytest.raises(ValueError): unique_groups(db,'missing')

def test_empty_group(db):
    with pytest.raises(ValueError): require_unique_groups(db,'items',[[]])

def test_scalar_group(db):
    with pytest.raises(ValueError): require_unique_groups(db,'items',['id'])

def test_duplicate_column(db):
    with pytest.raises(ValueError): require_unique_groups(db,'items',[['id','id']])

def test_empty_inventory(db):
    with pytest.raises(ValueError): require_unique_groups(db,'items',[])
