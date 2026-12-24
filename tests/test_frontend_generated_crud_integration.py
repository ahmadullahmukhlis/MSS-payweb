import argparse
from fastapi import FastAPI, Header
from fastapi.testclient import TestClient
from pydantic import BaseModel
from sqlalchemy import create_engine
from sqlalchemy.orm import Mapped, mapped_column, Session
from pyweb.database import Model
from pyweb.generated_routes import crud_router
from pyweb.cli_generators import configure, model_plan
from pyweb.cli_frontend_resource import frontend_resource_plan


class FrontendIntegrationProduct(Model):
    __tablename__ = "frontend_integration_products"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    owner: Mapped[int] = mapped_column(default=1)


class Payload(BaseModel):
    name: str


def test_generated_frontend_and_backend_paths_match():
    parser = argparse.ArgumentParser()
    configure("model", parser)
    plan = model_plan("Product", parser.parse_args(["--frontend"]))
    assert '"/api/products"' in plan["frontend/public/resources/products.js"]
    assert "path='/api/products'" in plan["routes/generated/Product.py"]
    legacy = model_plan("Product", parser.parse_args(["--routes"]))
    assert "path='/products'" in legacy["routes/generated/Product.py"]
    source = frontend_resource_plan("SLUG", "slugs")["frontend/public/resources/slugs.js"]
    assert 'title: "SLUG"' in source


def test_database_crud_lifecycle_and_scope(tmp_path):
    engine = create_engine("sqlite:///" + str(tmp_path / "crud.sqlite"))
    FrontendIntegrationProduct.__table__.create(engine)

    class DB:
        def dependency(self):
            with Session(engine) as session:
                try:
                    yield session
                    session.commit()
                except BaseException:
                    session.rollback()
                    raise

    def current_user(authorization: str | None = Header(default=None)):
        return {"Bearer one": 1, "Bearer two": 2}.get(authorization)

    app = FastAPI()
    app.include_router(crud_router(
        DB(), FrontendIntegrationProduct, Payload, Payload,
        path="/api/products", current_user=current_user,
        scope=lambda query, user, request: query.where("owner", user),
        authorize=lambda user, action, resource: user == 1 or action in ("view", "view_any"),
    ))
    one = {"Authorization": "Bearer one"}
    two = {"Authorization": "Bearer two"}
    try:
        with TestClient(app) as client:
            assert client.get("/api/products/_schema").status_code == 401
            assert client.get("/api/products/_schema", headers=one).status_code == 200
            created = client.post("/api/products", headers=one, json={"name": "Original"})
            assert created.status_code == 201
            identity = created.json()["id"]
            path = f"/api/products/{identity}"
            assert client.get(path, headers=two).status_code == 404
            assert client.get("/api/products", headers=two).json()["total"] == 0
            assert client.get(path, headers=one).json()["name"] == "Original"
            assert client.put(path, headers=one, json={"name": "Updated"}).status_code == 200
            assert client.get(path, headers=one).json()["name"] == "Updated"
            assert client.post("/api/products", headers=two, json={"name": "Denied"}).status_code == 403
            assert client.delete(path, headers=two).status_code == 404
            assert client.delete(path, headers=one).status_code == 204
            assert client.get(path, headers=one).status_code == 404
            assert client.get("/api/products", headers=one).json()["total"] == 0
    finally:
        engine.dispose()
