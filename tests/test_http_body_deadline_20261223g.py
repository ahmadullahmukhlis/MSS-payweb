import asyncio
import pytest
from pyweb import http_body_deadline as m

def receiver(*messages):
    rows=iter(messages)
    async def receive():return next(rows)
    return receive
def run(coro):return asyncio.run(coro)
def scope(path='/upload',method='POST',headers=()):
    return {'type':'http','path':path,'method':method,'headers':list(headers)}

def test_body_deadline():
    with pytest.raises(ValueError):m.body_deadline(float('nan'))

def test_intake_policy():
    assert m.intake_policy(seconds=2)['seconds']==2

def test_intake_route():
    with pytest.raises(ValueError):m.intake_route('POST','//x')

def test_intake_routes():
    assert m.intake_routes({('POST','/x'):{'max_bytes':10}})[('POST','/x')]['max_bytes']==10

def test_select_intake_policy():
    assert m.select_intake_policy(scope(),{},m.intake_policy())['seconds']==10

def test_read_body_deadline():
    async def slow():await asyncio.sleep(1)
    with pytest.raises(TimeoutError):run(m.read_body_deadline(scope(),slow,seconds=.001))

def test_intake_response():
    assert m.intake_response(408).status_code==408

def test_intake_admission():
    r=receiver({'type':'http.request','body':b'123'})
    body,error=run(m.intake_admission(scope(),r,m.intake_policy(max_bytes=2)));assert body is None and error.status_code==413

def test_body_deadline_middleware():
    from fastapi import FastAPI,Request
    import httpx
    app=FastAPI()
    @app.post('/upload')
    async def upload(request:Request):return {'body':(await request.body()).decode()}
    async def check():
        wrapped=m.body_deadline_middleware(app,routes={('POST','/upload'):{'max_bytes':3}})
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=wrapped),base_url='http://test') as c:
            assert (await c.post('/upload',content=b'abc')).json()=={'body':'abc'}
            assert (await c.post('/upload',content=b'abcd')).status_code==413
    run(check())

def test_install_body_deadline():
    from fastapi import FastAPI
    app=FastAPI();assert m.install_body_deadline(app) is app
