import pytest
from pyweb import installer_template_variable_validation as m
def sources():return {"a.txt":"Hello $name","b.txt":"$name $$"}

def test_template_variables():
    assert m.template_variables("$x $$ ${x}")==("x",)

def test_validate_values():
    with pytest.raises(ValueError):m.validate_values({"x":1})

def test_validate_template_paths():
    with pytest.raises(ValueError):m.validate_template_paths(["../file"])

def test_variable_inventory():
    assert m.variable_inventory(sources())=={"a.txt":("name",),"b.txt":("name",)}

def test_variable_report():
    assert m.variable_report(sources(),{})["missing"]==("name",)

def test_prepare_render():
    assert m.prepare_render(sources(),{"name":"Ada"})["b.txt"]=="Ada $"

def test_render_digest():
    assert len(m.render_digest({"a":"x"})["a"])==64

def test_render_report():
    assert m.render_report(sources(),{"name":"Ada"})["count"]==2

def test_template_changes():
    assert m.template_changes({"a":"$x"},{"a":"$y"})["variables_changed"]==("a",)

def test_require_render_digest():
    with pytest.raises(ValueError):m.require_render_digest(sources(),{"name":"Ada"},{})
