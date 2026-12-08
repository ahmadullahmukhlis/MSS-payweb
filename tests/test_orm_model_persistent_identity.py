import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.orm_model_persistent_identity import persistent_identity,same_identity
class IdentityItem(Model):
    __tablename__="persistent_identity_test"
    id:Mapped[int]=mapped_column(primary_key=True)
def test_identity():
    db=Database("sqlite://")
    IdentityItem.__table__.create(db.engine)
    with pytest.raises(ValueError):persistent_identity(IdentityItem(id=1))
    with db.transaction() as s:
        item=IdentityItem.create(s,id=1)
        assert persistent_identity(item)==(1,)
        assert same_identity(item,s.get(IdentityItem,1))
        assert not same_identity(item,IdentityItem(id=1))
