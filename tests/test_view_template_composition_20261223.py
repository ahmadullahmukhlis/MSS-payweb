import pytest
from pyweb.services import Views

@pytest.fixture
def views(tmp_path):
    (tmp_path / "page.html").write_text("Hello {{ name }}")
    (tmp_path / "base.html").write_text("Base")
    (tmp_path / "other.html").write_text('{% include "base.html" %}')
    (tmp_path / "block.html").write_text("{% block content %}{{ value }}{% endblock %}")
    (tmp_path / "mail").mkdir()
    (tmp_path / "mail" / "welcome.html").write_text("Welcome")
    return Views(tmp_path)


def test_render_with_status(views):
    assert views.render_with_status("page.html", 404, name="X").status_code == 404

def test_render_with_headers(views):
    assert views.render_with_headers("page.html", {"X-Test": "yes"}, name="X").headers["x-test"] == "yes"

def test_render_fragment(views):
    assert views.render_fragment("block.html", "content", value="x") == "x"

def test_template_blocks(views):
    assert views.template_blocks("block.html") == ("content",)

def test_template_references(views):
    assert views.template_references("other.html") == ("base.html",)

def test_templates_under(views):
    assert views.templates_under("mail") == ("mail/welcome.html",)

def test_missing_templates(views):
    assert views.missing_templates(["page.html", "absent.html"]) == ("absent.html",)

def test_clear_template_cache(views):
    assert views.exists("page.html") and views.clear_template_cache() >= 1

def test_render_chunks(views):
    assert b"".join(views.render_chunks("page.html", name="X")) == b"Hello X"

def test_template_inventory(views):
    assert views.template_inventory(["page.html"])["page.html"]["variables"] == ("name",)

def test_safe_html(views):
    assert b"&lt;" in views.render_with_status("page.html", 200, name="<").body
    with pytest.raises(ValueError):
        views.render_with_headers("page.html", {"Content-Length": "9"})

def test_output_budget(views):
    with pytest.raises(ValueError):
        list(views.render_chunks("page.html", max_bytes=2, name="X"))
