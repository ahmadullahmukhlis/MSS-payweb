import pytest
from fastapi import HTTPException
from sqlalchemy.orm import Mapped,mapped_column
from pyweb import Database,Model
from pyweb.database import SoftDeletes
from pyweb.nova_resources import AdminResources,Resource
from pyweb.nova_counts import resource_counts
from datetime import datetime,timezone
class Item(Model,SoftDeletes):
    __tablename__="nova_counts_test"
    id:Mapped[int]=mapped_column(primary_key=True)
    owner:Mapped[int]
def test_resource_counts_exclude_other_tenants_and_deleted_rows():
    db=Database("sqlite://");Item.__table__.create(db.engine)
    service=AdminResources(db,{"items":Resource(Item,("owner",),lambda u:Item.owner==u,lambda u,a:u==1)})
    try:
        with db.transaction() as s:s.add_all([Item(id=1,owner=1),Item(id=2,owner=2),Item(id=3,owner=1,deleted_at=datetime.now(timezone.utc))])
        assert resource_counts(service,1,["items"])=={"items":1}
        with pytest.raises(HTTPException):resource_counts(service,2,["items"])
        with pytest.raises(ValueError):resource_counts(service,1,["items","items"])
    finally:db.engine.dispose()
