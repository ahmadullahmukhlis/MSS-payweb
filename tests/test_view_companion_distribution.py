import importlib
from pathlib import Path
import pytest
@pytest.fixture
def pkg(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/"packages/view/src"))
    return importlib.import_module("mss_pyweb_view")
@pytest.fixture
def views(pkg,tmp_path):
    (tmp_path/"page.html").write_text("<p>{{ title }}</p>")
    return pkg.ComponentViews(tmp_path,pkg.Components())
def test_render(pkg,views):assert pkg.render_view(views,"page.html",context={"title":"Hello"}).body==b"<p>Hello</p>"
def test_escape(pkg,views):assert b"&lt;script&gt;" in pkg.render_view(views,"page.html",context={"title":"<script>"}).body
def test_status(pkg,views):assert pkg.render_view(views,"page.html",context={"title":"Error"},status=404).status_code==404
def test_cache(pkg,views):assert pkg.render_view(views,"page.html",context={"title":"x"}).headers["cache-control"]=="no-store"
def test_nosniff(pkg,views):assert pkg.render_view(views,"page.html",context={"title":"x"}).headers["x-content-type-options"]=="nosniff"
def test_traversal(pkg,views):
    with pytest.raises(ValueError):pkg.render_view(views,"../page.html")
def test_status_invalid(pkg,views):
    with pytest.raises(ValueError):pkg.render_view(views,"page.html",status=True)
def test_context_invalid(pkg,views):
    with pytest.raises(ValueError):pkg.render_view(views,"page.html",context={"name":"x"})
def test_type(pkg):
    with pytest.raises(TypeError):pkg.render_view(None,"page.html")
def test_component(pkg):
    c=pkg.Components();c.register("Title","<h1>{{ text }}</h1>",props=["text"])
    assert str(c.render("Title",props={"text":"Hi"}))=="<h1>Hi</h1>"
