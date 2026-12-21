import pytest
from pyweb import mail_template_context as t
def definition(): return t.template_definition("Hello {name}","Hi {name}",{"required":["name"]})
def registry(): return {"welcome":definition()}
def test_definition(): assert definition()["subject"]=="Hello {name}"
def test_registry(): assert t.template_registry(registry())==registry()
def test_fields(): assert t.template_registry_fields(registry())=={"welcome":("name",)}
def test_render(): assert t.template_render_named(registry(),"welcome",{"name":"A"})=={"subject":"Hello A","body":"Hi A"}
def test_batch():
    assert len(t.template_render_batch(registry(),[("welcome",{"name":"A"})]))==1
    with pytest.raises(ValueError): t.template_render_batch(registry(),[("welcome",{"name":"A"})],max_total=1)
def test_merge():
    with pytest.raises(ValueError): t.template_registry_merge(registry(),registry())
def test_select(): assert t.template_registry_select(registry(),["welcome"])==registry()
def test_changes(): assert t.template_registry_changes({},registry())["added"]==("welcome",)
def test_report(): assert t.template_context_report(registry(),"welcome",{})["unresolved"]==("name",)
def test_digest(): assert len(t.template_digest(registry(),"welcome"))==64
