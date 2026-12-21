from pyweb.database import Database
from sqlalchemy import text,select,literal

def test_scalar():
    db=Database('sqlite://')
    try:
        assert db.scalar(select(literal(3)))==3
    finally:
        db.engine.dispose()

def test_scalar_or_none():
    db=Database('sqlite://')
    try:
        assert db.scalar_or_none(text('SELECT 1 WHERE 1=0')) is None
    finally:
        db.engine.dispose()

def test_rows():
    db=Database('sqlite://')
    try:
        assert db.rows(text('SELECT 1 AS id'))==[{'id':1}]
    finally:
        db.engine.dispose()

def test_first_row():
    db=Database('sqlite://')
    try:
        assert db.first_row(text('SELECT 2 AS id'))=={'id':2}
    finally:
        db.engine.dispose()

def test_execute():
    db=Database('sqlite://')
    try:
        assert db.execute(text('CREATE TABLE sample (id INTEGER)'))==-1
    finally:
        db.engine.dispose()

def test_execute_many():
    db=Database('sqlite://')
    try:
        assert (db.execute(text('CREATE TABLE sample (id INTEGER)'))==-1) and db.execute_many(text('INSERT INTO sample VALUES (:id)'),[{'id':1},{'id':2}])==2
    finally:
        db.engine.dispose()

def test_run():
    db=Database('sqlite://')
    try:
        assert db.run(lambda s:s.execute(select(literal(5))).scalar_one())==5
    finally:
        db.engine.dispose()

def test_dialect_name():
    db=Database('sqlite://')
    try:
        assert db.dialect_name()=='sqlite'
    finally:
        db.engine.dispose()

def test_ping():
    db=Database('sqlite://')
    try:
        assert db.ping()
    finally:
        db.engine.dispose()

def test_dispose():
    db=Database('sqlite://')
    try:
        assert db.dispose() is None
    finally:
        db.engine.dispose()
