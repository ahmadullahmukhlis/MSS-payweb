import pytest
from fastapi import HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Mapped,mapped_column
from pyweb import Database,Model
from pyweb.nova_resources import Resource,AdminResources
from pyweb.nova_actions import Action,RecordActions
from pyweb.nova_action_inventory import available_actions
class Row(Model):
    __tablename__="nova_action_inventory_test"
    id:Mapped[int]=mapped_column(primary_key=True)
    owner:Mapped[int]
class Empty(BaseModel):pass

def test_inventory_rechecks_resource_and_record_policies():
    db=Database("sqlite://");Row.__table__.create(db.engine)
    try:
        with db.transaction() as s:s.add(Row(id=1,owner=1))
        registry=AdminResources(db,{"rows":Resource(Row,("owner",),lambda u:Row.owner==u,lambda u,a:a!="action:blocked")})
        handler=lambda *args:None
        actions=RecordActions(registry,{("rows","allowed"):Action(Empty,handler,lambda u,r:True),
            ("rows","blocked"):Action(Empty,handler,lambda u,r:True),
            ("rows","denied"):Action(Empty,handler,lambda u,r:False)})
        assert available_actions(actions,1,"rows",1)=={"id":1,"actions":["allowed"]}
        with pytest.raises(HTTPException):available_actions(actions,2,"rows",1)
    finally:db.engine.dispose()
