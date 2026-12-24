from fastapi import FastAPI,Request
from fastapi.testclient import TestClient
from pyweb.folio_navigation import Navigation,NavItem,navigation_router

def setup(root):
    (root/"index.html").write_text("Home")
    (root/"products").mkdir()
    (root/"products"/"[slug].html").write_text("{{ breadcrumbs[-1].url if breadcrumbs else 'hidden' }}")
    return [NavItem("pages.index","Home"),NavItem("pages.products.[slug]","Product",
               {"slug":"default"},parent="pages.index")]

def test_breadcrumb_uses_actual_parameter_and_prefix(tmp_path):
    items=setup(tmp_path)
    app=FastAPI()
    app.include_router(navigation_router(tmp_path,items,authorize=lambda *a:True),prefix="/shop")
    with TestClient(app) as client:
        assert client.get("/shop/products/actual").text=="/shop/products/actual"
        assert client.get("/shop/products/tea%20cup").text=="/shop/products/tea%20cup"

def test_active_parameter_authorized_not_default(tmp_path):
    items=setup(tmp_path)
    app=FastAPI()
    def authorize(request,page,params):
        return page.name=="pages.index" or params["slug"]=="actual"
    app.include_router(navigation_router(tmp_path,items,authorize=authorize))
    with TestClient(app) as client:
        assert client.get("/products/actual").text=="/products/actual"
        assert client.get("/products/default").status_code==404

def test_tree_preserves_parent_and_active(tmp_path):
    items=setup(tmp_path)
    app=FastAPI()
    app.include_router(navigation_router(tmp_path,items,authorize=lambda *a:True))
    nav=Navigation(tmp_path,items,authorize=lambda *a:True)
    @app.get("/tree")
    def tree(request:Request):
        return nav.tree(request,active="pages.products.[slug]",active_parameters={"slug":"tea"})
    with TestClient(app) as c:
        root=c.get("/tree").json()[0]
        assert root["name"]=="pages.index"
        assert root["children"]==[{"name":"pages.products.[slug]","label":"Product",
            "url":"/products/tea","active":True,"children":[]}]
