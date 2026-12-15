from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Model,Database
from pyweb.nova_resources import Resource,AdminResources
from fastapi import HTTPException
import pytest

class Detail937(Model):
    __tablename__="detail_937"
    id:Mapped[int]=mapped_column(primary_key=True)
    owner:Mapped[int]=mapped_column()
    title:Mapped[str]=mapped_column()

def test_detail_enforces_scope_and_projection():
    db=Database("sqlite:///:memory:")
    Detail937.__table__.create(db.engine)
    with db.transaction() as s:
        s.add_all([Detail937(id=1,owner=7,title="yes"),Detail937(id=2,owner=8,title="no")])
    registry=AdminResources(db,{"items":Resource(Detail937,("title",),lambda u:Detail937.owner==u,lambda u,a:True)})
    assert registry.detail(7,"items",1)=={"id":1,"fields":{"title":"yes"}}
    with pytest.raises(HTTPException) as e:registry.detail(7,"items",2)
    assert e.value.status_code==404
    db.engine.dispose()
