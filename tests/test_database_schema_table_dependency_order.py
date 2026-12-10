from sqlalchemy import MetaData,Table,Column,Integer,ForeignKey
from pyweb.database_schema_table_dependency_order import dependency_order
def test_order():
    m=MetaData()
    Table("parent",m,Column("id",Integer,primary_key=True))
    Table("child",m,Column("parent_id",Integer,ForeignKey("parent.id")))
    assert dependency_order(m)==["parent","child"]
