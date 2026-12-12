import pytest
from sqlalchemy import MetaData,Table,Column,Numeric
from pyweb.database import Database
from pyweb.database_migration_numeric_precision_contract import verify_precision
def test_precision():
    db=Database("sqlite://")
    metadata=MetaData()
    Table("amounts",metadata,Column("amount",Numeric(12,2)))
    metadata.create_all(db.engine)
    assert verify_precision(db,"amounts",{"amount":(12,2)})=={"amount":(12,2)}
    with pytest.raises(ValueError):verify_precision(db,"amounts",{"amount":(10,2)})
