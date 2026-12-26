import asyncio
import pytest
from fastapi import HTTPException
from pyweb import form_json_composite as forms

def test_authorize_before_read(monkeypatch):
    calls=[]
    async def read(request):
        calls.append("read")
        return {"name":"MSS"}
    monkeypatch.setattr(forms,"strict_json_dependency",lambda **options:read)
    form=object.__new__(forms.JsonCompositeForm)
    monkeypatch.setattr(form,"decode",lambda value:value)
    async def authorize(user,request):return user=="owner"
    resolve=form.async_policy_dependency(lambda:None,authorize)
    with pytest.raises(HTTPException) as exc:asyncio.run(resolve(None,"guest"))
    assert exc.value.status_code==403 and not calls
    assert asyncio.run(resolve(None,"owner"))=={"name":"MSS"}
    assert calls==["read"]
