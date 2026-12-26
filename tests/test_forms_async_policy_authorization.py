import asyncio
import pytest
from fastapi import HTTPException
from pyweb.form_typed_fields import Field,form_typed_resolve_async_policy

def test_policy_denied_before_request_access():
    async def authorize(user,request):return False
    with pytest.raises(HTTPException) as exc:
        asyncio.run(form_typed_resolve_async_policy(None,"user",{"name":Field()},authorize))
    assert exc.value.status_code==403

def test_async_policy_dependency():
    from fastapi import FastAPI,Depends
    from fastapi.testclient import TestClient
    from pyweb.form_typed_fields import form_typed_async_policy_dependency
    app=FastAPI()
    async def authorize(user,request):return user=="owner"
    dependency=form_typed_async_policy_dependency(lambda:"owner",authorize,{"name":Field()})
    @app.post("/form")
    def endpoint(values=Depends(dependency)):return values
    client=TestClient(app)
    assert client.post("/form",data={"name":"MSS"}).json()=={"name":"MSS"}
    assert client.post("/form",data={"unknown":"MSS"}).status_code==422
