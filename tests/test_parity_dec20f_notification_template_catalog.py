import pytest
from pyweb.notification_template_catalog import NotificationCatalog

def test_checked_render():
    catalog=NotificationCatalog({("welcome","en"):"Hello {{ name }}"})
    assert catalog.render_checked("welcome","ps",{"name":"Ada"})=="Hello Ada"
    with pytest.raises(ValueError,match="Missing template variables: name"):catalog.render_checked("welcome","en",{})
    with pytest.raises(ValueError):catalog.render_checked("welcome","en",{"name":"Ada"},max_output=2)
