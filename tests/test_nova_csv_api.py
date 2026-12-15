from fastapi import FastAPI,Header
from fastapi.testclient import TestClient
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.nova_resources import Resource,AdminResources
from pyweb.nova_csv_api import csv_router
class ExportRow(Model):
    __tablename__="test_nova_csv_api_rows"
    id:Mapped[int]=mapped_column(primary_key=True)
    owner:Mapped[int]
    title:Mapped[str]
def test_download_policy_and_cursor(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"csv.db"));ExportRow.__table__.create(db.engine)
    try:
        with db.transaction() as s:
            s.add_all([ExportRow(id=i,owner=owner,title=title) for i,owner,title in [(1,1,"=test"),(2,2,"hidden"),(3,1,"ok")]])
        service=AdminResources(db,{"rows":Resource(ExportRow,("title",),lambda u:ExportRow.owner==u,lambda u,a:u==1)})
        def current(x_user:int|None=Header(None)):return x_user
        app=FastAPI();app.include_router(csv_router(service,current))
        with TestClient(app) as c:
            assert c.get("/admin/exports/rows").status_code==401
            assert c.get("/admin/exports/rows",headers={"X-User":"2"}).status_code==403
            result=c.get("/admin/exports/rows?limit=1",headers={"X-User":"1"})
            assert result.status_code==200 and result.headers["X-Next-After"]=="1"
            assert result.headers["Content-Disposition"]=='attachment; filename="rows.csv"'
            assert "'=test" in result.text and "hidden" not in result.text
    finally:db.engine.dispose()
