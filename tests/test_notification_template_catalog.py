import pytest
from jinja2 import UndefinedError
from pyweb.notification_template_catalog import NotificationCatalog

def test_catalog():
    catalog=NotificationCatalog({("receipt","en"):"Hello {{ name }}"})
    assert catalog.render("receipt","ps",{"name":"<b>"})=="Hello &lt;b&gt;"
    with pytest.raises(UndefinedError):catalog.render("receipt","en",{})
    with pytest.raises(KeyError):catalog.render("missing","en",{})
