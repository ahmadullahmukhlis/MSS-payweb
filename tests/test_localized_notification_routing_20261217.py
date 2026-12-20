import pytest
from pyweb import notification_template_localization as m

def test_available_locales():
    assert m.LocalizedNotifications({"en":{},"ps":{}}).available_locales()==("en","ps")

def test_available_names():
    assert m.LocalizedNotifications({"en":{"x":"a"},"ps":{"y":"b"}}).available_names()==("x","y")

def test_locale_chain():
    assert m.LocalizedNotifications({"en":{}}).locale_chain("ps-AF")==("ps-AF","ps-af","ps","en")

def test_resolve_template():
    assert m.LocalizedNotifications({"en":{"x":"a"},"ps":{"x":"b"}}).resolve_template("ps-AF","x")==("ps","b")

def test_render_preferred():
    assert m.LocalizedNotifications({"en":{"x":"a"},"ps":{"x":"{{ name }}"}}).render_preferred("ps-AF","x",{"name":"Ali"})=="Ali"

def test_missing_names():
    assert m.LocalizedNotifications({"en":{"a":"a","b":"b"},"ps":{"a":"a"}}).missing_names("ps")==("b",)

def test_extra_names():
    assert m.LocalizedNotifications({"en":{"a":"a"},"ps":{"b":"b"}}).extra_names("ps")==("b",)

def test_coverage():
    assert m.LocalizedNotifications({"en":{"a":"a"},"ps":{}}).coverage("ps")== (0,1)

def test_with_locale():
    c=m.LocalizedNotifications({"en":{"a":"a"}});assert c.with_locale("ps",{"a":"b"}).render("ps","a",{})=="b" and "ps" not in c.catalog

def test_render_batch():
    assert m.LocalizedNotifications({"en":{"a":"{{ x }}"}}).render_batch("en",[("a",{"x":1}),("a",{"x":2})])==("1","2")
