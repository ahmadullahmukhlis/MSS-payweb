from pyweb import testing_application_lifespan_contract as m
from fastapi import FastAPI,Request
from contextlib import asynccontextmanager
import asyncio
import pytest
@asynccontextmanager
async def life(app): yield {'counter':0,'label':'test'}
app=FastAPI(lifespan=life)
@app.get('/state')
def state(request:Request):
    request.state.counter+=1
    return {'counter':request.state.counter,'label':request.state.label}

def test_lifespan_validate_local_path():
    assert m.lifespan_validate_local_path('/state')=='/state'

def test_lifespan_validate_paths():
    assert m.lifespan_validate_paths(['/state'])==('/state',)

def test_lifespan_request_batch():
    assert len(asyncio.run(m.lifespan_request_batch(app,['/state','/state'])))==2

def test_lifespan_json_batch():
    assert asyncio.run(m.lifespan_json_batch(app,['/state']))==({'counter':1,'label':'test'},)

def test_lifespan_assert_request_isolation():
    assert asyncio.run(m.lifespan_assert_request_isolation(app,'/state',{'counter':1,'label':'test'}))

def test_lifespan_status_batch():
    assert asyncio.run(m.lifespan_status_batch(app,['/state','/missing']))==(200,404)

def test_lifespan_require_statuses():
    assert asyncio.run(m.lifespan_require_statuses(app,['/state','/missing'],[200,404]))==(200,404)

def test_lifespan_state_key_inventory():
    assert m.lifespan_state_key_inventory({'b':1,'a':2})==('a','b')

def test_lifespan_require_exact_keys():
    assert m.lifespan_require_exact_keys({'a':1},['a'])==('a',)

def test_lifespan_request_report():
    assert asyncio.run(m.lifespan_request_report(app,['/state']))[0]['status']==200

def test_invalid_absolute_path():
    with pytest.raises(ValueError): m.lifespan_validate_local_path('//external')
