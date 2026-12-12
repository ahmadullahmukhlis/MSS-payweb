import pytest
from sqlalchemy import Table,Column,MetaData,String
from pyweb.database import Database
from pyweb.database_migration_column_length_audit import verify_lengths
def test_lengths():
    db=Database("sqlite://")
    m=MetaData()
    Table("names",m,Column("name",String(80)))
    m.create_all(db.engine)
    assert verify_lengths(db,"names",{"name":80})=={"name":80}
    with pytest.raises(ValueError):verify_lengths(db,"names",{"name":40})
