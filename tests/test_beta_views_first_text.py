import pytest
from pyweb.services import Views
from jinja2 import TemplateNotFound

def test_render_first_text(tmp_path):
    (tmp_path / "a.html").write_text("{{ value }}")
    views = Views(str(tmp_path))
    assert views.render_first_text(["missing.html", "a.html"], value="hello") == "hello"
    with pytest.raises(TemplateNotFound):
        views.render_first_text(["missing.html"])
    with pytest.raises(ValueError):
        views.render_first_text([])
