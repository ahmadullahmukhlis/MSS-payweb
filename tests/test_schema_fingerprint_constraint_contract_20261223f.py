import pytest
from sqlalchemy import create_engine,text
from pyweb import db_schema_fingerprint as m

def test_schema_table_selection():
    assert m.schema_table_selection(['b','a'])==('a','b')

def test_schema_column_contract():
    engine=create_engine('sqlite://');
    with engine.begin() as c:c.execute(text('create table a (id integer primary key)'))
    from sqlalchemy import inspect
    assert m.schema_column_contract(inspect(engine),'a')[0]['name']=='id'

def test_schema_index_contract():
    engine=create_engine('sqlite://')
    with engine.begin() as c:c.execute(text('create table a (id integer)'));c.execute(text('create index ix_a on a(id)'))
    from sqlalchemy import inspect
    assert m.schema_index_contract(inspect(engine),'a')[0]['columns']==('id',)

def test_schema_foreign_key_contract():
    engine=create_engine('sqlite://')
    with engine.begin() as c:c.execute(text('create table p (id integer primary key)'));c.execute(text('create table a (p integer references p(id))'))
    from sqlalchemy import inspect
    assert m.schema_foreign_key_contract(inspect(engine),'a')[0]['target']=='p'

def test_schema_unique_contract():
    engine=create_engine('sqlite://')
    with engine.begin() as c:c.execute(text('create table a (code text unique)'))
    from sqlalchemy import inspect
    assert m.schema_unique_contract(inspect(engine),'a')[0]['columns']==('code',)

def test_schema_detailed_snapshot():
    engine=create_engine('sqlite://')
    with pytest.raises(LookupError):m.schema_detailed_snapshot(engine,tables=['missing'])

def test_schema_detailed_diff():
    assert m.schema_detailed_diff({'a':{'columns':[]}},{'a':{'columns':[1]}})['changed']=={'a':('columns',)}

def test_schema_table_fingerprints():
    assert len(m.schema_table_fingerprints({'a':{}})['a'])==64

def test_schema_require_snapshot():
    engine=create_engine('sqlite://')
    with pytest.raises(LookupError):m.schema_require_snapshot(engine,{'a':{}})

def test_schema_snapshot_document():
    engine=create_engine('sqlite://')
    with engine.begin() as c:c.execute(text('create table a(id integer)'))
    assert len(m.schema_snapshot_document(engine,tables=['a'])['fingerprint'])==64
