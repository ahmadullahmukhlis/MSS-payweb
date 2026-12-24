import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import Text
from pyweb.database import Database, Model
from pyweb.generated_routes import crud_router
from pyweb.resource_tables import TableContract
from pyweb.resource_rich_content import RichTextField, sanitize_rich_text


@pytest.mark.parametrize("raw,expected", [
    ('<p onclick="alert(1)">Hello <strong>world</strong></p>', '<p>Hello <strong>world</strong></p>'),
    ('<script>alert(1)</script><svg><script>x</script></svg><p>OK</p>', '<p>OK</p>'),
    ('<img src=x onerror=alert(1)>&lt;script&gt;', '&lt;script&gt;'),
    ('<a href="javascript:alert(1)">Link</a>', 'Link'),
    ('<p><b>Unclosed', '<p><b>Unclosed</b></p>'),
])
def test_sanitize(raw, expected):
    assert sanitize_rich_text(raw) == expected


class RichRecord(Model):
    __tablename__ = "test_rich_records"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    content: Mapped[str] = mapped_column(Text)


class Payload(BaseModel):
    name: str
    content: str


def test_rich_resource(tmp_path):
    db = Database("sqlite:///" + str(tmp_path / "rich.sqlite"))
    RichRecord.__table__.create(db.engine)
    app = FastAPI()
    app.include_router(crud_router(db, RichRecord, Payload, Payload,
        path="/api/articles", current_user=lambda: 1,
        scope=lambda q,u,r:q, authorize=lambda u,a,r:True,
        contract=TableContract(fields=("id","name","content"), writable=("name","content")),
        rich_fields={"content":RichTextField(max_length=1000)}))
    try:
        with TestClient(app) as client:
            fields=client.get("/api/articles/_schema").json()["createSchema"]
            assert next(f for f in fields if f["key"]=="content")["type"]=="rich-editor"
            result=client.post("/api/articles",json={"name":"Article","content":"<p onclick='x'>Text</p><script>x</script>"})
            assert result.status_code==201
            assert result.json()["content"]=="<p>Text</p>"
            assert client.post("/api/articles",json={"name":"Long","content":"a"*1001}).status_code==422
    finally:
        db.dispose()
