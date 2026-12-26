import asyncio
import pytest
from fastapi import HTTPException
from pyweb import http_xml_intake as xml

def test_authorize_and_timeout(monkeypatch):
    calls=[]
    async def read(request,limits):
        calls.append(1)
        await asyncio.sleep(1)
    monkeypatch.setattr(xml,"xml_request",read)
    async def authorize(user,request):return user=="owner"
    dep=xml.xml_authorized_dependency(lambda:None,authorize,seconds=.001)
    with pytest.raises(HTTPException) as exc:asyncio.run(dep(None,"guest"))
    assert exc.value.status_code==403 and not calls
    with pytest.raises(HTTPException) as exc:asyncio.run(dep(None,"owner"))
    assert exc.value.status_code==408 and exc.value.headers["Cache-Control"]=="no-store"
