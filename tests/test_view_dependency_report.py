import pytest
from pyweb.services import Views

def test_dependency_report(tmp_path):
    (tmp_path / "a.html").write_text('{% include "b.html" %}{% include selected %}')
    (tmp_path / "b.html").write_text('{% include "a.html" %}{% include "missing.html" %}')
    report = Views(tmp_path).dependency_report("a.html")
    assert report == {"references": {"a.html": ("b.html",), "b.html": ("a.html", "missing.html")},
                      "missing": ("missing.html",), "dynamic": ("a.html",)}

def test_dependency_budget(tmp_path):
    (tmp_path / "a.html").write_text('{% include "b.html" %}')
    with pytest.raises(ValueError):
        Views(tmp_path).dependency_report("a.html", maximum=1)

def test_missing_root(tmp_path):
    assert Views(tmp_path).dependency_report("missing.html")["missing"] == ("missing.html",)
