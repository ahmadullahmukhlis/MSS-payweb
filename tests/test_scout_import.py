import httpx,json,pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb import Database,Model
from pyweb.scout import MeiliEngine
from pyweb.scout_import import ModelImport,wait_task
class Item(Model):
    __tablename__="scout_import_test"
    id:Mapped[int]=mapped_column(primary_key=True)
    owner:Mapped[int]
    title:Mapped[str]
def test_scoped_import_and_task():
    db=Database("sqlite://");Item.__table__.create(db.engine)
    with db.transaction() as s:s.add_all([Item(id=1,owner=1,title="a"),Item(id=2,owner=2,title="b"),Item(id=3,owner=1,title="c")])
    writes=[]
    def handler(req):
        if req.method=="POST":writes.extend(json.loads(req.content));return httpx.Response(200,json={"taskUid":1})
        return httpx.Response(200,json={"indexUid":"demo","status":"succeeded"})
    try:
        with httpx.Client(transport=httpx.MockTransport(handler)) as client:
            engine=MeiliEngine("https://search.example.test","secret","demo",fields=["id","title"],client=client)
            importer=ModelImport(db,engine,Item,lambda u:Item.owner==u,lambda r:{"id":str(r.id),"title":r.title})
            page=importer.batch(1,limit=1)
            assert page["next_after"]==1
            wait_task(engine,page["task"])
            assert importer.batch(1,after=1)["next_after"] is None
            assert writes==[{"id":"1","title":"a"},{"id":"3","title":"c"}]
    finally:db.engine.dispose()
