import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.folio_navigation import Navigation,NavItem,navigation_router


def setup(tmp_path):
    (tmp_path/"index.html").write_text("{% for n in navigation %}<a href='{{ n.url }}'>{{ n.label }}</a>{% endfor %}")
    (tmp_path/"products").mkdir()
    (tmp_path/"products"/"[slug].html").write_text("{% for n in breadcrumbs %}{{ n.label }}|{% endfor %}")
    return [NavItem("pages.index","Home"),NavItem("pages.products.[slug]","Product",{"slug":"tea"},parent="pages.index")]


def test_menu_breadcrumb_and_router_prefix(tmp_path):
    items=setup(tmp_path)
    app=FastAPI()
    app.include_router(navigation_router(tmp_path,items,authorize=lambda *a:True),prefix="/shop")
    client=TestClient(app)
    response=client.get("/shop/")
    assert response.status_code==200
    assert "/shop/products/tea" in response.text
    assert client.get("/shop/products/tea").text=="Home|Product|"


def test_hidden_pages_and_strict_authorization(tmp_path):
    items=setup(tmp_path)
    app=FastAPI()
    app.include_router(navigation_router(tmp_path,items,
        authorize=lambda r,p,params:p.name=="pages.index"))
    client=TestClient(app)
    assert "Product" not in client.get("/").text
    assert client.get("/products/tea").status_code==404


def test_hierarchy_and_invalid_parameters(tmp_path):
    items=setup(tmp_path)
    with pytest.raises(ValueError):
        Navigation(tmp_path,[NavItem("pages.index","Home",parent="pages.index")],authorize=lambda *a:True)
    with pytest.raises(ValueError):
        Navigation(tmp_path,[NavItem("pages.products.[slug]","Bad",{"slug":"../x"})],authorize=lambda *a:True)
    with pytest.raises(ValueError):
        Navigation(tmp_path,[items[0],items[0]],authorize=lambda *a:True)


def test_escaped_label(tmp_path):
    setup(tmp_path)
    app=FastAPI()
    app.include_router(navigation_router(tmp_path,[NavItem("pages.index","<script>")],
                                       authorize=lambda *a:True))
    assert "&lt;script&gt;" in TestClient(app).get("/").text
