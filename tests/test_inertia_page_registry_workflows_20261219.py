import pytest
from pyweb import inertia_component_registry_provider as m
from types import SimpleNamespace
def pages():return m.Pages(SimpleNamespace(render=lambda request,name,props,**kw:(name,props)),["Home","Users/Edit"])

def test_validate_names():
    with pytest.raises(ValueError):m.validate_names(["Home","Home"])

def test_component_names():
    assert m.component_names(pages())==("Home","Users/Edit")

def test_components_under():
    assert m.components_under(pages(),"Users")==("Users/Edit",)

def test_require_component():
    with pytest.raises(LookupError):m.require_component(pages(),"Missing")

def test_missing_components():
    assert m.missing_components(pages(),["Home","Missing"])==("Missing",)

def test_component_changes():
    assert m.component_changes(pages(),m.Pages(None,["Home"]))["removed"]==("Users/Edit",)

def test_restrict_pages():
    assert m.restrict_pages(pages(),["Home"]).names=={"Home"}

def test_extend_pages():
    assert "New" in m.extend_pages(pages(),["New"]).names

def test_render_authorized():
    with pytest.raises(PermissionError):m.render_authorized(pages(),None,"Home",authorize=lambda *a:False)

def test_registry_report():
    assert m.registry_report(pages())["namespaces"]==("Users",)
