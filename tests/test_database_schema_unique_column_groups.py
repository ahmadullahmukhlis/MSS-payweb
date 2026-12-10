import pytest
from sqlalchemy import MetaData,Table,Column,Integer,UniqueConstraint
from pyweb.database import Database
from pyweb.database_schema_unique_column_groups import require_unique_groups
def test_unique():
    db=Database("sqlite://")
    m=MetaData()
    Table("items",m,Column("a",Integer),Column("b",Integer),UniqueConstraint("a","b"))
    m.create_all(db.engine)
    assert require_unique_groups(db,"items",[("b","a")])
    with pytest.raises(ValueError):require_unique_groups(db,"items",[("a",)])
