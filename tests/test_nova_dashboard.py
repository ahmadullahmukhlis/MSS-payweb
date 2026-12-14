from fastapi import FastAPI,Header
from fastapi.testclient import TestClient
from sqlalchemy.orm import Mapped,mapped_column
from pyweb import Database,Model
from pyweb.nova_resources import AdminResources,Resource
from pyweb.nova_dashboard import dashboard_router
class Item(Model):
    __tablename__="nova_dashboard_test"
    id:Mapped[int]=mapped_column(primary_key=True)
    owner:Mapped[int]
    title:Mapped[str]
def test_html_scope_and_escaping(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"dashboard.db"));Item.__table__.create(db.engine)
    with db.transaction() as s:s.add_all([Item(id=1,owner=1,title="<script>bad</script>"),Item(id=2,owner=2,title="Private")])
    service=AdminResources(db,{"items":Resource(Item,("title",),lambda u:Item.owner==u,lambda u,a:True)})
    def current(x_user:int=Header(0)):return x_user
    app=FastAPI();app.include_router(dashboard_router(service,current,lambda u:u==1))
    try:
        with TestClient(app) as c:
            assert c.get("/admin/dashboard").status_code==403
            h={"X-User":"1"};p=c.get("/admin/dashboard/items",headers=h)
            assert p.status_code==200 and "&lt;script&gt;" in p.text and "Private" not in p.text
            assert c.get("/admin/dashboard/items/2",headers=h).status_code==404
    finally:db.engine.dispose()
