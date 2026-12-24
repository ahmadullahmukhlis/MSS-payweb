from fastapi import FastAPI, Header
from fastapi.testclient import TestClient
from pydantic import BaseModel
from sqlalchemy import JSON
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model
from pyweb.filesystem import Storage
from pyweb.generated_routes import crud_router
from pyweb.resource_tables import TableContract
from pyweb.resource_file_fields import FileField


class FileRecord(Model):
    __tablename__ = "test_private_file_records"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    owner: Mapped[int] = mapped_column(default=1)
    attachments: Mapped[list] = mapped_column(JSON)


class Payload(BaseModel):
    name: str
    attachments: list[dict]


def test_private_file_lifecycle(tmp_path):
    db = Database("sqlite:///" + str(tmp_path / "files.sqlite"))
    FileRecord.__table__.create(db.engine)
    disk = Storage(tmp_path / "private")
    def user(authorization: str | None = Header(default=None)):
        return {"Bearer one":1,"Bearer two":2}.get(authorization)
    app = FastAPI()
    app.include_router(crud_router(db,FileRecord,Payload,Payload,path="/api/documents",
        current_user=user,scope=lambda q,u,r:q.where("owner",u),
        authorize=lambda u,a,r:True,
        contract=TableContract(fields=("id","name","attachments"),writable=("name","attachments")),
        file_fields={"attachments":FileField(disk,b"x"*32,lambda u:u,max_bytes=64,max_files=2)}))
    base="/api/documents"
    headers={"Authorization":"Bearer one","Content-Type":"text/plain","X-File-Name":"hello.txt"}
    auth={"Authorization":"Bearer one"}
    other={"Authorization":"Bearer two"}
    try:
        with TestClient(app) as client:
            assert client.post(base+"/_files/attachments",content=b"hello").status_code==401
            assert client.post(base+"/_files/attachments",content=b"x"*65,headers=headers).status_code==413
            upload=client.post(base+"/_files/attachments",content=b"hello",headers=headers)
            assert upload.status_code==201
            ref=upload.json()
            assert disk.get(ref["key"])==b"hello"
            forged={**ref,"name":"forged.txt"}
            assert client.post(base,json={"name":"Test","attachments":[forged]},headers=auth).status_code==422
            assert client.post(base,json={"name":"Test","attachments":[ref]},headers=other).status_code==422
            created=client.post(base,json={"name":"Test","attachments":[ref]},headers=auth)
            assert created.status_code==201
            rid=created.json()["id"]
            url=f"{base}/{rid}/_files/attachments/0"
            assert client.get(url,headers=other).status_code==404
            download=client.get(url,headers=auth)
            assert download.content==b"hello"
            assert download.headers["content-disposition"].startswith("attachment;")
            assert download.headers["x-content-type-options"]=="nosniff"
            assert client.put(f"{base}/{rid}",json={"name":"Edited","attachments":[ref]},headers=auth).status_code==200
            assert client.put(f"{base}/{rid}",json={"name":"Edited","attachments":[]},headers=auth).status_code==200
            assert client.get(url,headers=auth).status_code==404
    finally:
        db.dispose()
