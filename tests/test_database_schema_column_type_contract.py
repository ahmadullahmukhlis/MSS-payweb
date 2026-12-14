import pytest
from sqlalchemy import MetaData,Table,Column,Integer,String
from pyweb.database import Database
from pyweb.database_schema_column_type_contract import verify_column_types
def test_types():
    db=Database("sqlite://")
    m=MetaData()
    Table("items",m,Column("id",Integer,primary_key=True),Column("name",String(50)))
    m.create_all(db.engine)
    assert verify_column_types(db,"items",{"id":Integer})=={"id":"INTEGER"}
    with pytest.raises(ValueError):verify_column_types(db,"items",{"id":String})
