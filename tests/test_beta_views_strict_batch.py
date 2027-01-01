import pytest
from pyweb.services import Views
from jinja2 import UndefinedError

def test_render_many_strict(tmp_path):
    (tmp_path / "a.html").write_text("{{ value }}")
    (tmp_path / "b.html").write_text("ok")
    views = Views(str(tmp_path))
    assert views.render_many_strict(["a.html", "b.html"], value="x") == {"a.html": "x", "b.html": "ok"}
    with pytest.raises(UndefinedError):
        views.render_many_strict(["a.html", "b.html"])
    with pytest.raises(ValueError):
        views.render_many_strict(["a.html", "a.html"])
    assert views.render_many_strict([]) == {}
