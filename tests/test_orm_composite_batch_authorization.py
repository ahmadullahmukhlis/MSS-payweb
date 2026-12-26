import pytest
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
from pyweb import orm_composite_identity as identity

class Base(DeclarativeBase):pass
class Item(Base):
    __tablename__="composite_batch_auth"
    tenant:Mapped[int]=mapped_column(primary_key=True)
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]

def test_batch_authorization(monkeypatch):
    calls=[]
    monkeypatch.setattr(identity,"identity_update_batch",lambda session,model,rows,**options:calls.append(rows) or len(rows))
    rows=[({"tenant":1,"id":1},{"name":"a"}),({"tenant":2,"id":1},{"name":"b"})]
    with pytest.raises(PermissionError):
        identity.identity_authorized_batch(None,Item,rows,actor="owner",authorize=lambda a,k,v:k["tenant"]==1,allowed=["name"])
    assert not calls
    assert identity.identity_authorized_batch(None,Item,rows,actor="owner",authorize=lambda *args:True,allowed=["name"])==2
