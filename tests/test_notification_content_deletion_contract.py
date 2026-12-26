from importlib.resources import files
from pyweb.database_notifications import NotificationContent

def test_payload_is_hidden_from_generic_model_serialization():
    row=NotificationContent(recipient="1",notification_id="a",topic="orders",payload='{"private":"data"}')
    assert "payload" not in row.to_dict()
    assert row.to_dict()["topic"]=="orders"

def test_ui_warns_about_cascade():
    source=files("pyweb").joinpath("templates","frontends","shared-ui","pages","auth","notification-inbox-panel.js.tmpl").read_text()
    assert "Any associated stored notification content will also be deleted." in source
    assert "Notification content is not deleted." not in source
