import pytest
from sqlalchemy import MetaData,Table,Column,Integer,text
from pyweb.database import Database
from pyweb.database_column_default_contract import verify_defaults
def test_defaults():
    db=Database("sqlite://")
    m=MetaData()
    Table("items",m,Column("quantity",Integer,server_default=text("0")),Column("other",Integer))
    m.create_all(db.engine)
    assert verify_defaults(db,"items",{"quantity":"0","other":None})=={"quantity":"0","other":None}
    with pytest.raises(ValueError):verify_defaults(db,"items",{"quantity":"1"})
