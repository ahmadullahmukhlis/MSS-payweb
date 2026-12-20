import pytest
from sqlalchemy import Table,Column,MetaData,String,Text
from pyweb.database import Database
from pyweb.database_migration_column_length_audit import verify_lengths as check
@pytest.fixture
def db():
    d=Database('sqlite://');m=MetaData()
    Table('names',m,Column('name',String(80)),Column('code',String(12)),Column('notes',Text))
    m.create_all(d.engine);yield d;d.engine.dispose()

def test_exact(db):
    assert check(db,'names',{'name':80})=={'name':80}

def test_mismatch(db):
    with pytest.raises(ValueError):check(db,'names',{'name':40})

def test_minimum(db):
    assert check(db,'names',{'name':40},minimum=True)=={'name':80}

def test_minimum_failure(db):
    with pytest.raises(ValueError):check(db,'names',{'name':81},minimum=True)

def test_multiple(db):
    assert check(db,'names',{'code':12,'name':80})=={'code':12,'name':80}

def test_missing(db):
    with pytest.raises(ValueError):check(db,'names',{'missing':1})

def test_unbounded_type(db):
    with pytest.raises(ValueError):check(db,'names',{'notes':1},minimum=True)

def test_invalid_length(db):
    with pytest.raises(ValueError):check(db,'names',{'name':True})

def test_invalid_mapping(db):
    with pytest.raises(ValueError):check(db,'names',[])

def test_invalid_mode(db):
    with pytest.raises(ValueError):check(db,'names',{'name':80},minimum=1)
