import pytest
from sqlalchemy import create_engine,text
from types import SimpleNamespace
from pyweb.database_index_prefix_coverage import index_coverage
@pytest.fixture
def db():
    e=create_engine('sqlite://')
    with e.begin() as c:
        c.execute(text('CREATE TABLE orders (tenant INTEGER, state TEXT, id INTEGER)'))
        c.execute(text('CREATE INDEX ix_a ON orders (tenant,state)'))
        c.execute(text('CREATE INDEX ix_b ON orders (tenant,id)'))
    yield SimpleNamespace(engine=e)
    e.dispose()
def run(db,req): return index_coverage(db,'orders',req)

def test_leading_column(db):
    assert run(db,{'tenant':['tenant']})['covered']['tenant']==('ix_a','ix_b')

def test_exact_prefix(db):
    assert run(db,{'a':['tenant','state']})['covered']['a']==('ix_a',)

def test_nonleading(db):
    assert run(db,{'state':['state']})['missing']==('state',)

def test_reverse_order(db):
    assert run(db,{'a':['state','tenant']})['missing']==('a',)

def test_too_long(db):
    assert run(db,{'a':['tenant','state','id']})['missing']==('a',)

def test_mixed_requirements(db):
    assert run(db,{'a':['tenant'],'b':['id']})['missing']==('b',)

def test_duplicate_columns(db):
    with pytest.raises(ValueError): run(db,{'a':['tenant','tenant']})

def test_empty_prefix(db):
    with pytest.raises(ValueError): run(db,{'a':[]})

def test_empty_policy(db):
    with pytest.raises(ValueError): run(db,{})

def test_unknown_table(db):
    with pytest.raises(ValueError): index_coverage(db,'missing',{'a':['id']})
