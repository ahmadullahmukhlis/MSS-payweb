import pytest
from pyweb.services import Views

def test_missing_variables_many(tmp_path):
    (tmp_path / "a.html").write_text("{{ name }} {{ age }}")
    (tmp_path / "b.html").write_text("{{ name }}")
    views = Views(str(tmp_path))
    assert views.missing_variables_many(["a.html", "b.html"], {"name": "A"}) == {"a.html": ("age",), "b.html": ()}
    with pytest.raises(ValueError):
        views.missing_variables_many(["a.html", "a.html"], {})
    with pytest.raises(ValueError):
        views.missing_variables_many([], None)
