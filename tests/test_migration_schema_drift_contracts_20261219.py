import pytest
from pyweb import database_migration_table_declaration_diff as m
from sqlalchemy import create_engine,MetaData,Table,Column,Integer
from types import SimpleNamespace
def fixture():
    engine=create_engine("sqlite://")
    actual=MetaData()
    Table("items",actual,Column("id",Integer))
    actual.create_all(engine)
    expected=MetaData()
    Table("items",expected,Column("id",Integer),Column("value",Integer))
    return SimpleNamespace(engine=engine),expected

def test_declared_tables():
    assert m.declared_tables(fixture()[1])==("items",)

def test_existing_tables():
    assert m.existing_tables(fixture()[0])==("items",)

def test_missing_tables():
    assert m.missing_tables(*fixture())==()

def test_extra_tables():
    assert m.extra_tables(*fixture())==()

def test_missing_columns():
    assert m.missing_columns(m.compare_columns(*fixture()))=={"items":("value",)}

def test_extra_columns():
    assert m.extra_columns(m.compare_columns(*fixture()))=={}

def test_drift_summary():
    assert m.drift_summary(m.compare_columns(*fixture()))["missing_columns"]==1

def test_schema_report():
    assert m.schema_report(*fixture())["summary"]["affected_tables"]==1

def test_require_declared_columns():
    with pytest.raises(ValueError):m.require_declared_columns(*fixture())

def test_require_schema_match():
    with pytest.raises(ValueError):m.require_schema_match(*fixture())
