from pyweb.database_transactions import *
import pytest
from sqlalchemy import create_engine,text
from sqlalchemy.orm import Session
@pytest.fixture
def session():
    engine=create_engine("sqlite://")
    with engine.begin() as c:
        c.execute(text("CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT)"))
        c.execute(text("INSERT INTO items VALUES (1,'a'),(2,'b')"))
    with Session(engine) as s:
        yield s
    engine.dispose()

def test_execute_column(session):
    assert execute_column(session,text("SELECT * FROM items ORDER BY id"),"name")==["a","b"]

def test_execute_maximum_rows(session):
    assert len(execute_maximum_rows(session,text("SELECT * FROM items"),maximum=2))==2

def test_execute_pairs(session):
    assert execute_pairs(session,text("SELECT * FROM items"),"id","name")=={1:"a",2:"b"}

def test_execute_grouped_rows(session):
    assert execute_grouped_rows(session,text("SELECT * FROM items"),"name")["a"]==[{"id":1,"name":"a"}]

def test_execute_required_columns(session):
    assert execute_required_columns(session,text("SELECT * FROM items ORDER BY id"),["name"])==[{"name":"a"},{"name":"b"}]

def test_execute_scalar_default(session):
    assert execute_scalar_default(session,text("SELECT id FROM items WHERE id=9"),0)==0

def test_execute_nonempty_rows(session):
    assert len(execute_nonempty_rows(session,text("SELECT * FROM items")))==2

def test_execute_row_report(session):
    assert execute_row_report(session,text("SELECT * FROM items WHERE id=9"))["empty"]

def test_execute_all_exist(session):
    assert execute_all_exist(session,[(text("SELECT id FROM items WHERE id=:id"),{"id":1})])

def test_execute_savepoint_steps(session):
    assert (session.begin() and execute_savepoint_steps(session,[lambda s:execute_scalar(s,text("SELECT count(*) FROM items"))]))==(2,)
