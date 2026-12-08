import pytest
from pyweb.notification_delivery_fanout import fanout

def test_independent():
    sent=[]
    def fail(*args): raise OSError()
    result=fanout({"mail":fail,"sms":lambda *args:sent.append(args)},"user","hello")
    assert [r.accepted for r in result]==[False,True]
    assert result[0].error_type=="OSError"
    assert sent==[("user","hello")]

def test_invalid():
    with pytest.raises(ValueError): fanout({},"a","b",selected=["missing"])
