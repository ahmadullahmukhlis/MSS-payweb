import httpx
from sqlalchemy.orm import Mapped,mapped_column
from pyweb import Database,Model
from pyweb.scout import MeiliEngine
from pyweb.scout_hydration import search_models
class Item(Model):
    __tablename__="scout_hydration_test"
    id:Mapped[int]=mapped_column(primary_key=True)
    owner:Mapped[int]
    title:Mapped[str]
def test_search_rechecks_current_scope_and_order():
    db=Database("sqlite://");Item.__table__.create(db.engine)
    with db.transaction() as s:s.add_all([Item(id=1,owner=1,title="Current"),Item(id=2,owner=2,title="Private"),Item(id=3,owner=1,title="Third")])
    hits={"hits":[{"id":"3","title":"stale"},{"id":"2"},{"id":"1"},{"id":"4"}]}
    try:
        with httpx.Client(transport=httpx.MockTransport(lambda req:httpx.Response(200,json=hits))) as client:
            engine=MeiliEngine("https://search.example.test","secret","demo",fields=["id","title"],client=client)
            result=search_models(db,engine,Item,1,"query",scope=lambda u:Item.owner==u,project=lambda r:r.title)
            assert result==["Third","Current"]
    finally:db.engine.dispose()
