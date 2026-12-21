from sqlalchemy import MetaData,Table,Column,Integer,create_engine
from types import SimpleNamespace
from pyweb.database_schema_required_tables import SchemaContract
from pyweb.database_schema_required_tables import schema_contract_from_metadata, schema_contract_subset, schema_contract_changes, schema_contract_json, schema_contract_from_json, schema_contract_digest, schema_contract_check_many, schema_contract_require_many, schema_contract_gate, schema_contract_missing_tables

def test_schema_contract_from_metadata():
    meta=MetaData();Table('items',meta,Column('id',Integer,primary_key=True));engine=create_engine('sqlite://');meta.create_all(engine);db=SimpleNamespace(engine=engine);c=SchemaContract({'items':['id']})
    assert schema_contract_from_metadata(meta).columns('items')==('id',)


def test_schema_contract_subset():
    meta=MetaData();Table('items',meta,Column('id',Integer,primary_key=True));engine=create_engine('sqlite://');meta.create_all(engine);db=SimpleNamespace(engine=engine);c=SchemaContract({'items':['id']})
    assert schema_contract_subset(c,[]).tables()==()


def test_schema_contract_changes():
    meta=MetaData();Table('items',meta,Column('id',Integer,primary_key=True));engine=create_engine('sqlite://');meta.create_all(engine);db=SimpleNamespace(engine=engine);c=SchemaContract({'items':['id']})
    assert schema_contract_changes(c,c.with_columns('items',['name']))['changed']==('items',)


def test_schema_contract_json():
    meta=MetaData();Table('items',meta,Column('id',Integer,primary_key=True));engine=create_engine('sqlite://');meta.create_all(engine);db=SimpleNamespace(engine=engine);c=SchemaContract({'items':['id']})
    assert 'items' in schema_contract_json(c)


def test_schema_contract_from_json():
    meta=MetaData();Table('items',meta,Column('id',Integer,primary_key=True));engine=create_engine('sqlite://');meta.create_all(engine);db=SimpleNamespace(engine=engine);c=SchemaContract({'items':['id']})
    assert schema_contract_from_json(schema_contract_json(c)).as_dict()==c.as_dict()


def test_schema_contract_digest():
    meta=MetaData();Table('items',meta,Column('id',Integer,primary_key=True));engine=create_engine('sqlite://');meta.create_all(engine);db=SimpleNamespace(engine=engine);c=SchemaContract({'items':['id']})
    assert len(schema_contract_digest(c))==64


def test_schema_contract_check_many():
    meta=MetaData();Table('items',meta,Column('id',Integer,primary_key=True));engine=create_engine('sqlite://');meta.create_all(engine);db=SimpleNamespace(engine=engine);c=SchemaContract({'items':['id']})
    assert schema_contract_check_many(db,{'core':c})['core']['ready']


def test_schema_contract_require_many():
    meta=MetaData();Table('items',meta,Column('id',Integer,primary_key=True));engine=create_engine('sqlite://');meta.create_all(engine);db=SimpleNamespace(engine=engine);c=SchemaContract({'items':['id']})
    assert schema_contract_require_many(db,{'core':c})['core']['ready']


def test_schema_contract_gate():
    meta=MetaData();Table('items',meta,Column('id',Integer,primary_key=True));engine=create_engine('sqlite://');meta.create_all(engine);db=SimpleNamespace(engine=engine);c=SchemaContract({'items':['id']})
    assert schema_contract_gate(db,c)()


def test_schema_contract_missing_tables():
    meta=MetaData();Table('items',meta,Column('id',Integer,primary_key=True));engine=create_engine('sqlite://');meta.create_all(engine);db=SimpleNamespace(engine=engine);c=SchemaContract({'items':['id']})
    assert schema_contract_missing_tables(c.with_table('missing',['id']),db)==('missing',)
