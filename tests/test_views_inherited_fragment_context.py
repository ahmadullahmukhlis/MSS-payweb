import pytest
from pyweb.services import Views

def test_fragment_resolves_super_and_template_variables(tmp_path):
    (tmp_path / "base.html").write_text("{% block content %}Base{% endblock %}")
    (tmp_path / "child.html").write_text("{% extends 'base.html' %}{% set label = 'Child' %}{% block content %}{{ super() }} {{ label }} {{ value }}{% endblock %}")
    assert Views(tmp_path).render_fragment("child.html", "content", value="<x>") == "Base Child &lt;x&gt;"

def test_fragment_resolves_inherited_only_block(tmp_path):
    (tmp_path / "base.html").write_text("{% block content %}{{ value }}{% endblock %}")
    (tmp_path / "child.html").write_text("{% extends 'base.html' %}")
    assert Views(tmp_path).render_fragment("child.html", "content", value="Hello") == "Hello"

def test_missing_fragment_still_raises(tmp_path):
    (tmp_path / "base.html").write_text("Hello")
    with pytest.raises(KeyError):
        Views(tmp_path).render_fragment("base.html", "absent")
