import pytest
from pyweb.notification_payload_budget import encode_notification

def test_nested_payload_keys():
    assert encode_notification({"data":[{"id":1}]})==b'{"data":[{"id":1}]}'
    with pytest.raises(ValueError):
        encode_notification({"data":{1:"a","1":"b"}})
    data={}
    data["loop"]=data
    with pytest.raises(ValueError):
        encode_notification(data)
