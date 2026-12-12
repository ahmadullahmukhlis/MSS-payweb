from sqlalchemy import MetaData,Table,Column,Integer
from pyweb.database import Database
from pyweb.database_migration_table_declaration_diff import compare_columns
def test_diff():
    db=Database("sqlite://")
    existing=MetaData()
    Table("items",existing,Column("id",Integer,primary_key=True),Column("old",Integer))
    existing.create_all(db.engine)
    expected=MetaData()
    Table("items",expected,Column("id",Integer,primary_key=True),Column("new",Integer))
    Table("other",expected,Column("id",Integer,primary_key=True))
    assert compare_columns(db,expected)==[{"table":"items","missing_columns":["new"],"extra_columns":["old"]},{"table":"other","missing_table":True}]
