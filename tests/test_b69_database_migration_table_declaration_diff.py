import pytest
from types import SimpleNamespace
from sqlalchemy import MetaData,Table,Column,Integer,create_engine
from pyweb.database_migration_table_declaration_diff import compare_columns
@pytest.fixture
def db():
    e=create_engine("sqlite://")
    with e.begin() as c:
        c.exec_driver_sql("CREATE TABLE a (physical INTEGER, extra INTEGER)")
        c.exec_driver_sql("CREATE TABLE b (id INTEGER)")
    yield SimpleNamespace(engine=e)
    e.dispose()
def metadata(*cols):
    m=MetaData()
    Table("a",m,*cols)
    return m
def test_physical_name(db):
    assert compare_columns(db,metadata(Column("physical",Integer,key="logical"),Column("extra",Integer)))==[]
def test_missing_column(db): assert compare_columns(db,metadata(Column("missing",Integer)))[0]["missing_columns"]==["missing"]
def test_extra_column(db): assert compare_columns(db,metadata(Column("physical",Integer)))[0]["extra_columns"]==["extra"]
def test_extra_table(db): assert compare_columns(db,MetaData(),include_extra_tables=True)==[{"table":"a","extra_table":True},{"table":"b","extra_table":True}]
def test_default_ignores_extra(db): assert compare_columns(db,MetaData())==[]
def test_missing_table(db):
    m=MetaData()
    Table("missing",m,Column("id",Integer))
    assert compare_columns(db,m)==[{"table":"missing","missing_table":True}]
def test_expected_budget(db):
    with pytest.raises(ValueError):compare_columns(db,metadata(Column("a",Integer),Column("b",Integer)),max_columns=1)
def test_actual_budget(db):
    with pytest.raises(ValueError):compare_columns(db,metadata(Column("physical",Integer)),max_columns=1)
def test_extra_budget(db):
    with pytest.raises(ValueError):compare_columns(db,MetaData(),include_extra_tables=True,max_tables=1)
def test_flag():
    with pytest.raises(ValueError):compare_columns(None,MetaData(),include_extra_tables=1)
