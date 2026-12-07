import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect
from pyweb import Application, Database, Model
from pyweb.auth import Auth
from pyweb.distributed import BroadcastBus
from pyweb.websocket_broadcast import websocket_router


@pytest.fixture
def setup(tmp_path):
    db=Database('sqlite:///'+str(tmp_path/'ws.sqlite'))
    auth=Auth(db,secure_cookies=False)
    bus=BroadcastBus(db)
    Model.metadata.create_all(db.engine)
    allowed={'yes':True}
    app=Application()
    app.include_router(auth.router)
    app.include_router(websocket_router(bus,auth,lambda user,channel:
        allowed['yes'] and user['id']==1 and channel=='orders',
        origins=['http://testserver'],interval=.05))
    with TestClient(app) as client:
        data={'email':'ws@example.org','password':'test-password-123'}
        assert client.post('/auth/register',json=data).status_code==201
        csrf=client.post('/auth/session/login',json=data).json()['csrf_token']
        yield client,bus,allowed,csrf


def test_events_cursor_and_policy_recheck(setup):
    client,bus,allowed,_=setup
    first=bus.publish('orders',{'old':1})
    bus.publish('private',{'secret':1})
    last=bus.publish('orders',{'new':2})
    with client.websocket_connect('/broadcast/ws/orders?after='+str(first),headers={'Origin':'http://testserver'}) as ws:
        assert ws.receive_json()=={'events':[{'id':last,'payload':{'new':2}}]}
        allowed['yes']=False
        with pytest.raises(WebSocketDisconnect) as exc:
            ws.receive_json()
        assert exc.value.code==1008


def test_origin_and_channel_rejection(setup):
    client,_,_,_=setup
    for path,headers in [
        ('/broadcast/ws/orders',{}),
        ('/broadcast/ws/orders',{'Origin':'https://evil.example'}),
        ('/broadcast/ws/private',{'Origin':'http://testserver'}),
        ('/broadcast/ws/orders?after=-1',{'Origin':'http://testserver'}),
        ('/broadcast/ws/orders?after=1&after=2',{'Origin':'http://testserver'}),
    ]:
        with pytest.raises(WebSocketDisconnect) as exc:
            with client.websocket_connect(path,headers=headers): pass
        assert exc.value.code==1008


def test_read_only_socket_and_logout(setup):
    client,bus,_,csrf=setup
    bus.publish('orders',{'ready':True})
    with client.websocket_connect('/broadcast/ws/orders',headers={'Origin':'http://testserver'}) as ws:
        ws.receive_json()
        ws.send_json({'publish':'not allowed'})
        with pytest.raises(WebSocketDisconnect) as exc: ws.receive_json()
        assert exc.value.code==1008
    assert client.post('/auth/session/logout',headers={'X-CSRF-Token':csrf}).status_code==204
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect('/broadcast/ws/orders',headers={'Origin':'http://testserver'}): pass


def test_configuration_rejects_wildcard():
    with pytest.raises(ValueError):
        websocket_router(None,None,None,origins=['*'])
