import pytest
from jinja2 import UndefinedError
from pyweb.notification_template_localization import LocalizedNotifications

def test_localization():
    renderer=LocalizedNotifications({"en":{"welcome":"Hello {{ name }}"},"fr":{"welcome":"Bonjour {{ name }}"}})
    assert renderer.render("fr","welcome",{"name":"Sam"})=="Bonjour Sam"
    assert renderer.render("unknown","welcome",{"name":"Sam"})=="Hello Sam"
    with pytest.raises(UndefinedError):renderer.render("en","welcome",{})
