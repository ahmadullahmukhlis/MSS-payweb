import pytest
from fastapi import FastAPI,WebSocket
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect
from pyweb.security_websocket_origin_guard import WebSocketOriginGuard
def test_origin():
    app=FastAPI()
    app.add_middleware(WebSocketOriginGuard,origins=["https://example.org"])
    @app.websocket("/ws")
    async def socket(ws:WebSocket):
        await ws.accept()
        await ws.send_text("ok")
        await ws.close()
    c=TestClient(app)
    with pytest.raises(WebSocketDisconnect):
        with c.websocket_connect("/ws",headers={"Origin":"https://other.org"}):pass
    with c.websocket_connect("/ws",headers={"Origin":"https://example.org"}) as ws:assert ws.receive_text()=="ok"
