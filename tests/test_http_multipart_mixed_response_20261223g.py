import pytest
from email.parser import BytesParser
from email import policy
from pyweb import http_multipart_mixed_response as m
def test_multipart():
    response=m.multipart_response([m.json_part("a",{"x":1}),m.make_part("b","text/plain",b"hello")])
    raw=b"Content-Type: "+response.headers["content-type"].encode()+b"\r\n\r\n"+response.body
    msg=BytesParser(policy=policy.default).parsebytes(raw)
    assert [p.get_payload(decode=True) for p in msg.iter_parts()]==[b'{"x":1}',b"hello"]
def test_policy():
    with pytest.raises(PermissionError):m.authorized_multipart([m.json_part("a",{})],1,lambda *_:False)
    with pytest.raises(ValueError):m.make_part("a\n","text/plain",b"")
