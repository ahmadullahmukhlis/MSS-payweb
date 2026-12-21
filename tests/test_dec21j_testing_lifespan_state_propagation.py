import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI,Request
@asynccontextmanager
async def _life(app):yield {'x':1}
def _app():
    app=FastAPI(lifespan=_life)
    @app.get('/')
    def route(request:Request):return {'x':request.state.x}
    return app
async def _request(factory):
    async with factory(_app()) as (client,state):return (await client.get('/')).json()['x']

from pyweb.testing_application_lifespan_contract import lifespan_state_app, lifespan_state_subset, lifespan_state_changes, lifespan_state_require_absent, lifespan_state_client, lifespan_state_request, lifespan_state_callback, lifespan_state_assert_response, lifespan_state_cycle_requests, lifespan_state_isolation

def test_lifespan_state_app():
    assert callable(lifespan_state_app(FastAPI(),{'x':1}))


def test_lifespan_state_subset():
    assert lifespan_state_subset({'x':1},['x'])=={'x':1}


def test_lifespan_state_changes():
    assert lifespan_state_changes({}, {'x':1})['added']==('x',)


def test_lifespan_state_require_absent():
    assert lifespan_state_require_absent({'x':1},['y'])=={'x':1}


def test_lifespan_state_client():
    assert asyncio.run(_request(lifespan_state_client))==1


def test_lifespan_state_request():
    assert asyncio.run(lifespan_state_request(_app(),'/')).json()=={'x':1}


def test_lifespan_state_callback():
    assert asyncio.run(lifespan_state_callback(_app(),lambda c,s:s['x']))==1


def test_lifespan_state_assert_response():
    assert asyncio.run(lifespan_state_assert_response(_app(),'/',{'x':1})).status_code==200


def test_lifespan_state_cycle_requests():
    assert len(asyncio.run(lifespan_state_cycle_requests(_app(),'/')))==2


def test_lifespan_state_isolation():
    assert asyncio.run(lifespan_state_isolation(_app(),'/'))==({'x':1},{'x':1})
