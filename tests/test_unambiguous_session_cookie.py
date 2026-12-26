import pytest
from fastapi import HTTPException
from starlette.requests import Request
from pyweb.security import Sessions

TOKEN="a"*43
OTHER="b"*43

def request(*headers):
    return Request({"type":"http","method":"GET","path":"/","headers":[(name.encode(),value.encode()) for name,value in headers]})

def test_target_cookie_is_unambiguous():
    service=Sessions(object())
    assert service.request_token(request(("cookie","theme=dark; pyweb_session="+TOKEN)))==TOKEN
    assert service.request_token(request(("cookie","theme=dark"),("cookie","theme=light; pyweb_session="+TOKEN)))==TOKEN
    assert service.request_token(request(("cookie","theme=dark"))) is None
    for headers in (
        [("cookie","pyweb_session="+TOKEN+"; pyweb_session="+OTHER)],
        [("cookie","pyweb_session="+TOKEN),("cookie","pyweb_session="+TOKEN)],
        [("cookie","pyweb_session=invalid")],
        [("cookie","pyweb_session")],
        [("cookie",'pyweb_session="'+TOKEN+'"')],
        [("cookie","x="+"a"*16384+"; pyweb_session="+TOKEN)],
    ):
        with pytest.raises(HTTPException) as exc:service.request_token(request(*headers))
        assert exc.value.status_code==401

def test_duplicate_cookie_rejected_before_database_access():
    service=Sessions(object())
    req=request(("cookie","pyweb_session="+TOKEN+"; pyweb_session="+OTHER))
    for operation in (lambda:service.current(req),lambda:service.restore(req),lambda:service.csrf_token(req,1),lambda:service.revoke(req,None)):
        with pytest.raises(HTTPException) as exc:operation()
        assert exc.value.status_code==401
