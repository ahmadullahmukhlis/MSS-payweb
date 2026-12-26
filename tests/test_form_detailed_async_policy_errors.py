import asyncio
import pytest
from fastapi import HTTPException
from pyweb import form_json_detailed as forms

def test_async_detailed_errors(monkeypatch):
    calls=[]
    async def read(request):calls.append(1);return {}
    monkeypatch.setattr(forms,"strict_json_dependency",lambda **options:read)
    form=object.__new__(forms.DetailedJsonCompositeForm)
    monkeypatch.setattr(form,"result",lambda data:{"valid":False,"data":None,"errors":{"name":["Field is required."]}})
    async def authorize(user,request):return user=="owner"
    resolve=form.async_policy_dependency(lambda:None,authorize)
    with pytest.raises(HTTPException) as exc:asyncio.run(resolve(None,"guest"))
    assert exc.value.status_code==403 and not calls
    with pytest.raises(HTTPException) as exc:asyncio.run(resolve(None,"owner"))
    assert exc.value.status_code==422 and exc.value.detail["errors"]=={"name":["Field is required."]}
