import pytest
from sqlalchemy import text
from itertools import repeat
from pyweb.database import Database
from pyweb.database_schema_primary_key_contract import check_primary_keys as check
@pytest.fixture
def db():
    d=Database('sqlite://')
    with d.engine.begin() as c:
        c.execute(text('CREATE TABLE memberships (user_id INTEGER, team_id INTEGER, PRIMARY KEY (user_id, team_id))'))
        c.execute(text('CREATE TABLE simple (id INTEGER PRIMARY KEY)'))
    yield d;d.engine.dispose()

def test_ordered(db):
    assert check(db,{'memberships':['user_id','team_id']})=={}

def test_reversed(db):
    assert check(db,{'memberships':['team_id','user_id']})=={'memberships':{'expected':['team_id','user_id'],'actual':['user_id','team_id']}}

def test_unordered(db):
    assert check(db,{'memberships':['team_id','user_id']},ordered=False)=={}

def test_wrong_columns(db):
    assert check(db,{'memberships':['user_id']},ordered=False)

def test_single(db):
    assert check(db,{'simple':['id']})=={}

def test_missing(db):
    assert check(db,{'absent':['id']})=={'absent':{'expected':['id'],'actual':None}}

def test_duplicate(db):
    with pytest.raises(ValueError):check(db,{'simple':['id','id']})

def test_scalar(db):
    with pytest.raises(ValueError):check(db,{'simple':'id'})

def test_infinite(db):
    with pytest.raises(ValueError):check(db,{'simple':repeat('id')})

def test_invalid_mode(db):
    with pytest.raises(ValueError):check(db,{},ordered=1)
