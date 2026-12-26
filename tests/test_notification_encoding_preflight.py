import pytest
from pyweb.notification_payload_budget import encode_notification,decode_notification

def test_exact_utf8_and_escape_accounting():
    for payload in ({"text":"😀"}, {"text":"\n\t\""}, {"array":(True,False,None,1,1.2)}, {"x":{"a":[1,2]}}):
        data=encode_notification(payload)
        assert encode_notification(payload,maximum=len(data))==data
        with pytest.raises(ValueError):encode_notification(payload,maximum=len(data)-1)
        assert encode_notification(decode_notification(data))==data

def test_preflight_rejects_invalid_payloads():
    for value in ("x"*1000000,"\ud800",10**5000,float("nan"),float("inf"),{1:"invalid"},object()):
        with pytest.raises(ValueError):encode_notification({"value":value},maximum=100)
    cycle=[];cycle.append(cycle)
    with pytest.raises(ValueError,match="Cyclic"):encode_notification({"x":cycle})
    shared=[1,2]
    assert encode_notification({"a":shared,"b":shared})==b'{"a":[1,2],"b":[1,2]}'
    for maximum in (True,1,16777217):
        with pytest.raises(ValueError):encode_notification({},maximum=maximum)
