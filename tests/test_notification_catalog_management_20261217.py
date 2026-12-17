import pytest
from pyweb import notification_template_catalog as m

def test_template_names():
    assert m.NotificationCatalog({("welcome","en"):"Hi"}).template_names()==("welcome",)

def test_locales():
    assert m.NotificationCatalog({("x","en"):"a",("x","ps"):"b"}).locales("x")==("en","ps")

def test_has_template():
    assert not m.NotificationCatalog({("x","en"):"a"}).has_template("x","ps")

def test_resolve_locale():
    assert m.NotificationCatalog({("x","en"):"a"}).resolve_locale("x","ps")=="en"

def test_missing_templates():
    assert m.NotificationCatalog({("x","en"):"a"}).missing_templates("ps")==("x",)

def test_required_variables():
    assert m.NotificationCatalog({("x","en"):"Hi {{ user }}"}).required_variables("x","en")==("user",)

def test_missing_variables():
    assert m.NotificationCatalog({("x","en"):"{{ user }}"}).missing_variables("x","en",{})==("user",)

def test_render_exact():
    with pytest.raises(KeyError):
        m.NotificationCatalog({("x","en"):"a"}).render_exact("x","ps",{})

def test_render_many():
    assert m.NotificationCatalog({("x","en"):"Hi"}).render_many("x",["en","ps"],{})=={"en":"Hi","ps":"Hi"}

def test_with_templates():
    c=m.NotificationCatalog({("x","en"):"a"});assert c.with_templates({("x","en"):"b"}).render("x","en",{})=="b" and c.render("x","en",{})=="a"
