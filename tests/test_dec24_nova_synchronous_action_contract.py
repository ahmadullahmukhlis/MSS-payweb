import pytest
from pydantic import BaseModel
from sqlalchemy.orm import Mapped,mapped_column
from pyweb import Database,Model
from pyweb.nova_resources import Resource,AdminResources
from pyweb.nova_actions import Action,RecordActions
from pyweb.nova_action_inventory import available_actions

class Item(Model):
    __tablename__="nova_sync_contract_test"
    id:Mapped[int]=mapped_column(primary_key=True)
    owner:Mapped[int]
    title:Mapped[str]

class Rename(BaseModel):
    title:str

@pytest.fixture
def db(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"nova.db"))
    Item.__table__.create(db.engine)
    with db.transaction() as s:s.add(Item(id=1,owner=1,title="Before"))
    yield db
    db.engine.dispose()

def service(db,handler,permit=lambda *a:True):
    resources=AdminResources(db,{"items":Resource(Item,("title",),lambda u:Item.owner==u,lambda *a:True)})
    return RecordActions(resources,{("items","rename"):Action(Rename,handler,permit)})

def test_async_handler_rejected_and_transaction_rolled_back(db):
    async def deferred():return None
    def handler(session,row,data):
        row.title=data.title
        return deferred()
    svc=service(db,handler)
    with pytest.raises(TypeError):svc.execute(1,"items",1,"rename",{"title":"After"})
    assert svc.detail(1,"items",1)["fields"]=={"title":"Before"}

def test_async_policy_rejected_in_execution_and_inventory(db):
    async def permit(*args):return True
    svc=service(db,lambda *a:pytest.fail("Handler executed"),permit)
    with pytest.raises(TypeError):svc.execute(1,"items",1,"rename",{"title":"After"})
    with pytest.raises(TypeError):available_actions(svc,1,"items",1)

def test_sync_handler_still_completes(db):
    svc=service(db,lambda s,row,data:setattr(row,"title",data.title))
    assert svc.execute(1,"items",1,"rename",{"title":"After"})=={"completed":True}
    assert svc.detail(1,"items",1)["fields"]=={"title":"After"}
