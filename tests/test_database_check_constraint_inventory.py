import pytest
from sqlalchemy import MetaData,Table,Column,Integer,CheckConstraint
from pyweb.database import Database
from pyweb.database_check_constraint_inventory import require_checks
def test_checks():
    db=Database("sqlite://")
    m=MetaData()
    Table("items",m,Column("quantity",Integer),CheckConstraint("quantity >= 0",name="positive_quantity"))
    m.create_all(db.engine)
    assert require_checks(db,"items",["positive_quantity"])
    with pytest.raises(ValueError):require_checks(db,"items",["missing"])
