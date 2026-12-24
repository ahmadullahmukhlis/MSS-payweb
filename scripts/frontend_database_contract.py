"""Browser integration against real FastAPI/SQLite via Playwright request routing."""
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

from fastapi import FastAPI, Header
from fastapi.testclient import TestClient
from playwright.sync_api import sync_playwright, expect
from pydantic import BaseModel
from sqlalchemy import create_engine
from sqlalchemy.orm import Mapped, mapped_column, Session
from pyweb.database import Model
from pyweb.generated_routes import crud_router


class BrowserProduct(Model):
    __tablename__ = "browser_acceptance_products"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    owner: Mapped[int] = mapped_column(default=1)


class Payload(BaseModel):
    name: str


def main(url):
    with tempfile.TemporaryDirectory() as directory:
        engine = create_engine("sqlite:///" + str(Path(directory) / "browser.sqlite"))
        BrowserProduct.__table__.create(engine)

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
            return {"Bearer browser-one": 1, "Bearer browser-two": 2}.get(authorization)

        app = FastAPI()
        app.include_router(crud_router(
            DB(), BrowserProduct, Payload, Payload, path="/api/products",
            current_user=current_user,
            scope=lambda query, user, request: query.where("owner", user),
            authorize=lambda user, action, resource: user == 1 or action in ("view", "view_any"),
        ))
        try:
            with TestClient(app) as client, sync_playwright() as p:
                browser = p.chromium.launch()
                try:
                    page = browser.new_page()

                    def forward(route):
                        request = route.request
                        parts = urlsplit(request.url)
                        path = parts.path + ("?" + parts.query if parts.query else "")
                        headers = {key: value for key, value in request.headers.items()
                                   if key in ("authorization", "content-type", "accept")}
                        response = client.request(request.method, path, headers=headers,
                                                  content=request.post_data_buffer)
                        route.fulfill(status=response.status_code,
                                      content_type=response.headers.get("content-type", "application/json"),
                                      body=response.content)

                    page.route("**/api/products**", forward)
                    page.goto(url)
                    page.evaluate("""async () => {
                      await import('/components/resource-page.js');
                      const resource = document.createElement('mss-resource-page');
                      resource.id = 'database-contract';
                      resource.configure({path:'/api/products', getToken:()=> 'browser-one'});
                      document.body.append(resource);
                    }""")
                    resource = page.locator("#database-contract")
                    expect(resource.get_by_text("No matching records")).to_be_visible()
                    resource.get_by_role("button", name="Add record").click()
                    dialog = resource.locator("mss-dialog")
                    dialog.get_by_label("Name", exact=True).fill("Browser product")
                    dialog.get_by_role("button", name="Save").click()
                    expect(resource.get_by_text("Browser product", exact=True)).to_be_visible()
                    headers = {"Authorization": "Bearer browser-one"}
                    identity = client.get("/api/products", headers=headers).json()["data"][0]["id"]
                    assert client.get(f"/api/products/{identity}", headers={"Authorization": "Bearer browser-two"}).status_code == 404
                    resource.get_by_role("button", name="Edit", exact=True).click()
                    dialog.get_by_label("Name", exact=True).fill("Updated product")
                    dialog.get_by_role("button", name="Save").click()
                    expect(resource.get_by_text("Updated product", exact=True)).to_be_visible()
                    page.evaluate("""async identity => {
                      const {bindWidgetPersistence} = await import('/core/widget-persistence.js');
                      const widget = document.createElement('mss-autocomplete');
                      widget.items = [{label:'Widget product', value:'Widget product'}];
                      const save = document.createElement('button');
                      save.textContent = 'Save widget';
                      save.id = 'widget-save';
                      const status = document.createElement('p');
                      status.id = 'widget-status';
                      document.body.append(widget, save, status);
                      bindWidgetPersistence(widget,{path:'/api/products',recordId:identity,
                        getToken:()=> 'browser-one',field:'name',saveButton:save,status});
                      widget.dispatchEvent(new CustomEvent('mss-select',{detail:'Widget product'}));
                    }""", identity)
                    page.locator("#widget-save").click()
                    expect(page.locator("#widget-status")).to_have_text("Saved")
                    assert client.get(f"/api/products/{identity}", headers=headers).json()["name"] == "Widget product"
                    resource.get_by_role("button", name="Refresh", exact=True).click()
                    expect(resource.get_by_text("Widget product", exact=True)).to_be_visible()
                    resource.get_by_role("button", name="Delete", exact=True).click()
                    resource.locator("mss-confirm").get_by_role("button", name="Delete", exact=True).click()
                    expect(resource.get_by_text("No matching records")).to_be_visible()
                    assert client.get(f"/api/products/{identity}", headers=headers).status_code == 404
                finally:
                    browser.close()
        finally:
            engine.dispose()


if __name__ == "__main__":
    main(sys.argv[1])
