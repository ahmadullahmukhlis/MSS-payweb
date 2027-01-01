import pytest
from pyweb.services import Views

def test_render_many_bounded(tmp_path):
    (tmp_path / "a.html").write_text("{{ value }}", encoding="utf-8")
    (tmp_path / "b.html").write_text("ok", encoding="utf-8")
    views = Views(str(tmp_path))
    assert views.render_many_bounded(["a.html", "b.html"], max_bytes=4, value="é") == {"a.html": "é", "b.html": "ok"}
    with pytest.raises(ValueError):
        views.render_many_bounded(["a.html", "b.html"], max_bytes=3, value="é")
    with pytest.raises(ValueError):
        views.render_many_bounded(["a.html", "a.html"])
