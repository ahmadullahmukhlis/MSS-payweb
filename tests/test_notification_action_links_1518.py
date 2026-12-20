import pytest
from pyweb.notification_action_links import NotificationAction
def test_action():
    a=NotificationAction("View","https://example.org/orders/1")
    assert a.as_dict()=={"label":"View","url":"https://example.org/orders/1"}
    with pytest.raises(ValueError): NotificationAction("","https://example.org")
    with pytest.raises(ValueError): NotificationAction("View","javascript:alert(1)")
    with pytest.raises(ValueError): NotificationAction("View","https://user@example.org")
    with pytest.raises(ValueError): NotificationAction("View","https://example.org/\n")
