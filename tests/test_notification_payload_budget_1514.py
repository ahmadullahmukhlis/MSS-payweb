import pytest
from pyweb.notification_payload_budget import encode_notification
def test_payload():
    assert encode_notification({})==b"{}"
    assert encode_notification({"a":1})==b'{"a":1}'
    assert encode_notification({"x":"é"}).decode()== '{"x":"é"}'
    with pytest.raises(ValueError): encode_notification({"a":1},maximum=2)
    with pytest.raises(ValueError): encode_notification({"a":float("nan")})
