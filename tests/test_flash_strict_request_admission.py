import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.session_flash import SessionFlash
from pyweb.session_flash_api import public_flash_router
from pyweb.strict_account_json_route import strict_account_json_route

def test_flash_request_admission():
    service=SessionFlash(None)
    calls=[]
    def peek(request,names):
        calls.append(names);return {"notice":"ok"}
    service.peek_many=peek
    app=FastAPI()
    app.include_router(public_flash_router(service,public_keys=("notice",)))
    c=TestClient(app);p="/account/flash/peek";h={"Content-Type":"application/json"}
    for body,status in [(b'{"names":["notice"],"names":["notice"]}',400),(b'{"names":',400),(b'[]',422),(b'{"names":["notice"],"extra":true}',422),(b'{"names":["notice"],"padding":"'+b'x'*9000+b'"}',413)]:
        result=c.post(p,content=body,headers=h)
        assert result.status_code==status,result.text
        assert result.headers["cache-control"]=="private, no-store"
    assert c.post(p,content=b'{"names":["notice"]}',headers={"Content-Type":"text/plain"}).status_code==415
    assert c.post(p,content=b'{"names":["notice"]}',headers={**h,"Content-Encoding":"gzip"}).status_code==415
    assert calls==[]
    assert c.post(p,json={"names":["notice"]}).json()=={"data":{"notice":"ok"}}
    assert calls==[["notice"]]
    for name in ("__proto__","constructor","prototype"):
        with pytest.raises(ValueError):public_flash_router(service,public_keys=(name,))
    with pytest.raises(ValueError):strict_account_json_route(max_bytes=True)
