import json
from contextlib import nullcontext
import httpx,pytest
from sqlalchemy import select
from sqlalchemy.orm import Mapped,mapped_column
from pyweb import Database,Model
from pyweb.queue import Queue,Job
from pyweb.scout import MeiliEngine
from pyweb.scout_sync import SearchSync
class Item(Model):
    __tablename__="scout_sync_test"
    id:Mapped[int]=mapped_column(primary_key=True)
    owner:Mapped[int]
    title:Mapped[str]
def test_transactional_enqueue_and_latest_projection():
    db=Database("sqlite://")
    for m in (Job,Item):m.__table__.create(db.engine)
    calls=[]
    def provider(req):
        calls.append((req.method,req.url.path,json.loads(req.content) if req.content else None))
        return httpx.Response(200,json={"taskUid":1})
    try:
        with httpx.Client(transport=httpx.MockTransport(provider)) as client:
            engine=MeiliEngine("https://search.example.test","secret","demo",fields=["id","title"],client=client)
            queue=Queue(db)
            sync=SearchSync(queue,engine,Item,job="index",scope=lambda:Item.owner==1,
                project=lambda row:{"id":str(row.id),"title":row.title},lock=lambda *a:nullcontext(),wait=lambda *a:None)
            with pytest.raises(RuntimeError):
                with db.transaction() as s:
                    sync.enqueue(s,1)
                    raise RuntimeError("rollback")
            with db.transaction() as s:assert s.scalar(select(Job)) is None
            with db.transaction() as s:
                s.add(Item(id=1,owner=1,title="Old"));sync.enqueue(s,1)
            with db.transaction() as s:s.get(Item,1).title="New"
            sync.handle({"id":1})
            assert calls[-1][2]==[{"id":"1","title":"New"}]
            with db.transaction() as s:s.get(Item,1).owner=2
            sync.handle({"id":1})
            assert calls[-1][0]=="DELETE"
    finally:db.engine.dispose()
