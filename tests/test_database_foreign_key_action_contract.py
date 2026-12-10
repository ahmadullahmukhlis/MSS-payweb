import pytest
from sqlalchemy import MetaData,Table,Column,Integer,ForeignKey
from pyweb.database import Database
from pyweb.database_foreign_key_action_contract import verify_actions
def test_actions():
    db=Database("sqlite://")
    m=MetaData()
    Table("parent",m,Column("id",Integer,primary_key=True))
    Table("child",m,Column("parent_id",Integer,ForeignKey("parent.id",ondelete="CASCADE")))
    m.create_all(db.engine)
    assert verify_actions(db,"child",{("parent_id",):{"ondelete":"CASCADE"}})
    with pytest.raises(ValueError):verify_actions(db,"child",{("parent_id",):{"ondelete":"RESTRICT"}})
